"""Read one job message and run that job.

The offset is saved only when the row is finished. A finished row is not run
again. A missing row is not left blocking the lane.

The same worker reads `contract-checker-clauses` first. After three finished
clauses it takes one waiting contract, then the count starts again. If no
contract is waiting, the count starts again and clauses continue.
"""

from __future__ import annotations

import json
import logging
import os
import time

from core.job_message import CLAUSE_TOPIC, TOPIC
from core.jobs import LiveCheck, claim_message_job

log = logging.getLogger("worker")
GROUP = "contract-checker-workers"
CLAUSES_BEFORE_CONTRACT = 3
_CAPACITY_NAMES = {
    "RateLimitError",
    "APITimeoutError",
    "APIConnectionError",
    "ResourceExhausted",
    "TooManyRequests",
    "ServiceUnavailable",
    "DeadlineExceeded",
    "OperationalError",
    "InterfaceError",
    "TimeoutError",
    "ConnectionError",
    "ConnectTimeout",
    "ReadTimeout",
}


def retry_wait_seconds(attempt: int) -> int:
    """1, 2, 4, ... seconds, and never more than 60."""
    if attempt < 0:
        attempt = 0
    return min(60, 2 ** attempt)


def capacity_error(exc: BaseException) -> bool:
    """A provider or database problem. It is not a bad file or a bad check."""
    status = getattr(exc, "status_code", None)
    if status is None:
        status = getattr(exc, "http_status", None)
    if status in (429, 503, 504):
        return True
    if type(exc).__name__ in _CAPACITY_NAMES:
        return True
    return isinstance(exc, (TimeoutError, ConnectionError))


JOB_FAILURE_LIMIT = 3
_job_failures: dict[str, int] = {}


def note_job_failure(job_id: str) -> int:
    """Count one failure of this job. A provider or database wait does not call this."""
    key = f"cc:jobtries:{job_id}"
    if os.getenv("CACHE_BACKEND", "sqlite").strip().lower() == "redis":
        try:
            from core.company_budget import _client

            client = _client()
            count = int(client.incr(key))
            if count == 1:
                client.expire(key, 86400)
            return count
        except Exception:
            log.exception("job try count failed %s", job_id)
    _job_failures[job_id] = _job_failures.get(job_id, 0) + 1
    return _job_failures[job_id]


def clear_job_failure(job_id: str) -> None:
    """Drop the failure count after the job is finished or copied to the dead letter."""
    _job_failures.pop(job_id, None)
    if os.getenv("CACHE_BACKEND", "sqlite").strip().lower() != "redis":
        return
    try:
        from core.company_budget import _client

        _client().delete(f"cc:jobtries:{job_id}")
    except Exception:
        log.exception("job try count clear failed %s", job_id)


def consume_value(value: dict, claim, run) -> bool:
    """Run the named job when it still needs work. True means save the offset."""
    if not isinstance(value, dict):
        return True
    company_id = (value.get("company_id") or "").strip()
    job_id = (value.get("job_id") or "").strip()
    if not company_id or not job_id:
        return True
    job = claim(company_id, job_id)
    if isinstance(job, LiveCheck):
        return False
    if job is None:
        return True
    try:
        run(job)
    except Exception:
        log.exception("failed %s", job_id)
        return False
    return True


def next_topic(finished: int, clause_ready: bool, contract_ready: bool) -> str:
    """The topic this worker reads next: clause, contract, or nothing."""
    if finished < CLAUSES_BEFORE_CONTRACT and clause_ready:
        return "clause"
    if contract_ready:
        return "contract"
    if clause_ready:
        return "clause"
    return ""


def next_finished(finished: int, took: str) -> int:
    """The clause count after one message is saved."""
    if took == "contract":
        return 0
    if took == "clause" and finished >= CLAUSES_BEFORE_CONTRACT:
        return 1
    if took == "clause":
        return finished + 1
    return finished


def _poll_topic(consumer, topic: str):
    """Read one record from this topic. A record from the other topic is put back."""
    from kafka import TopicPartition

    assignment = list(consumer.assignment())
    wanted = [item for item in assignment if item.topic == topic]
    other = [item for item in assignment if item.topic != topic]
    if other:
        consumer.pause(*other)
    if wanted:
        consumer.resume(*wanted)
    batches = consumer.poll(timeout_ms=1000, max_records=1)
    for records in batches.values():
        for record in records:
            if record.topic == topic:
                return record
            consumer.seek(TopicPartition(record.topic, record.partition), record.offset)
    return None


def _save_record(consumer, record, run, waits: dict[str, int]) -> bool:
    """Save the offset after the row is finished. Otherwise read this record again."""
    from kafka import TopicPartition

    value = record.value
    if consume_value(value, claim_message_job, run):
        consumer.commit()
        job_id = value.get("job_id", "") if isinstance(value, dict) else ""
        waits.pop(job_id, None)
        log.info("saved %s", job_id)
        return True
    consumer.seek(TopicPartition(record.topic, record.partition), record.offset)
    job_id = value.get("job_id", "") if isinstance(value, dict) else ""
    attempt = waits.get(job_id, 0)
    time.sleep(retry_wait_seconds(attempt))
    waits[job_id] = attempt + 1
    return False


def consume_forever(run) -> None:
    """Read clauses first, then one contract, until the process stops."""
    from kafka import KafkaConsumer

    servers = [
        item.strip()
        for item in (os.getenv("KAFKA_BOOTSTRAP_SERVERS") or "").split(",")
        if item.strip()
    ]
    consumer = KafkaConsumer(
        CLAUSE_TOPIC,
        TOPIC,
        bootstrap_servers=servers,
        group_id=GROUP,
        enable_auto_commit=False,
        auto_offset_reset="earliest",
        max_poll_records=1,
        max_poll_interval_ms=1800000,
        value_deserializer=lambda raw: json.loads(raw.decode("utf-8")),
    )
    try:
        waits: dict[str, int] = {}
        finished = 0
        while True:
            if finished < CLAUSES_BEFORE_CONTRACT:
                record = _poll_topic(consumer, CLAUSE_TOPIC)
                if record is not None:
                    if _save_record(consumer, record, run, waits):
                        finished = next_finished(finished, "clause")
                    continue
            record = _poll_topic(consumer, TOPIC)
            if record is not None:
                if _save_record(consumer, record, run, waits):
                    finished = next_finished(finished, "contract")
                continue
            if finished < CLAUSES_BEFORE_CONTRACT:
                continue
            record = _poll_topic(consumer, CLAUSE_TOPIC)
            if record is not None:
                if _save_record(consumer, record, run, waits):
                    finished = next_finished(finished, "clause")
                continue
            finished = 0
    finally:
        consumer.close()
