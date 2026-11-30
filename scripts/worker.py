"""Claim one job at a time and run the checker. This process has no HTTP port."""

from __future__ import annotations

import logging
import os
import socket
import time

from core.jobs import claim_next, mark_failed, mark_succeeded
from scripts.prepare_runtime import prepare
from services.contract_check import run_job

log = logging.getLogger("worker")


def worker_log_format() -> str:
    """Name this worker copy on every line. Docker keeps standard output."""
    return f"worker {socket.gethostname()} %(message)s"


def run_once() -> bool:
    """Claim one queued job. Return False when the queue is empty."""
    job = claim_next()
    if job is None:
        return False
    run_claimed(job)
    return True


def run_claimed(job: dict) -> None:
    """Run a job this process already owns."""
    secrecy = os.getenv("DOCUMENT_SECRECY", "0").strip().lower() not in {"", "0", "false", "no"}
    token = None
    forget_job_key = None
    reset_document_key = None
    log.info("claimed %s %s", job["job_id"], job["kind"])
    if secrecy and job["kind"] not in ("vendor.deleted", "report.deleted"):
        try:
            from core.document_secrecy import (
                forget_job_key as _forget_job_key,
                load_job_key,
                reset_document_key as _reset_document_key,
                set_document_key,
            )
        except ImportError:
            secrecy = False
        else:
            forget_job_key = _forget_job_key
            reset_document_key = _reset_document_key
            key = load_job_key(job["job_id"])
            if key is None:
                from core.job_consumer import JOB_FAILURE_LIMIT, clear_job_failure, note_job_failure, retry_wait_seconds
                from core.job_publisher import publish_dead
                while True:
                    count = note_job_failure(job["job_id"])
                    if count >= JOB_FAILURE_LIMIT:
                        sent = publish_dead(job.get("org_id", ""), job["job_id"], "")
                        if sent is False:
                            time.sleep(retry_wait_seconds(max(count - 1, 0)))
                            continue
                        log.info("failed %s %s", job["job_id"], job["kind"])
                        mark_failed(job["job_id"], "Document key is required")
                        clear_job_failure(job["job_id"])
                        return
                    time.sleep(retry_wait_seconds(max(count - 1, 0)))
                return
            token = set_document_key(key)
    attempt = 0
    try:
        while True:
            try:
                result = run_job(job)
                mark_succeeded(job["job_id"], result)
                log.info("finished %s %s", job["job_id"], job["kind"])
                from core.job_consumer import clear_job_failure
                clear_job_failure(job["job_id"])
                return
            except Exception as exc:
                from core.job_consumer import capacity_error, clear_job_failure, note_job_failure, retry_wait_seconds
                from core.job_publisher import publish_dead
                from core.jobs import extend_running_lease
                if capacity_error(exc):
                    delay = retry_wait_seconds(attempt)
                    attempt += 1
                    log.info("wait %ss %s", delay, job["job_id"])
                    extend_running_lease(job["job_id"])
                    time.sleep(delay)
                    continue
                count = note_job_failure(job["job_id"])
                if count < 3:
                    delay = retry_wait_seconds(count - 1)
                    log.info("wait %ss %s", delay, job["job_id"])
                    extend_running_lease(job["job_id"])
                    time.sleep(delay)
                    continue
                file_key = ""
                files = job.get("files") or []
                if files and isinstance(files[0], dict):
                    file_key = files[0].get("object_key") or ""
                sent = publish_dead(job.get("org_id", ""), job["job_id"], file_key)
                if sent is False:
                    delay = retry_wait_seconds(count - 1)
                    log.info("wait %ss %s", delay, job["job_id"])
                    time.sleep(delay)
                    continue
                log.exception("failed %s %s", job["job_id"], job["kind"])
                mark_failed(job["job_id"], str(exc))
                clear_job_failure(job["job_id"])
                return
    finally:
        if forget_job_key is not None:
            forget_job_key(job["job_id"])
        if token is not None and reset_document_key is not None:
            reset_document_key(token)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format=worker_log_format())
    logging.getLogger("kafka").setLevel(logging.WARNING)
    prepare()
    if (os.getenv("KAFKA_BOOTSTRAP_SERVERS") or "").strip():
        from core.job_consumer import consume_forever
        while True:
            try:
                consume_forever(run_claimed)
            except Exception:
                log.exception("kafka consumer stopped")
                time.sleep(float(os.getenv("JOB_POLL_SECONDS", "1")))
        return
    wait = float(os.getenv("JOB_POLL_SECONDS", "1"))
    while True:
        if not run_once():
            time.sleep(wait)


if __name__ == "__main__":
    main()
