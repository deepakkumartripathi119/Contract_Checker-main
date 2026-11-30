"""Publish one job message after its row is committed.

The worker still claims the row from the database. A missing broker does not
undo that row.
"""

from __future__ import annotations

import json
import logging
import os
from contextvars import ContextVar

from core.job_message import (
    CLAUSE_TOPIC,
    DEAD_TOPIC,
    TOPIC,
    clause_message,
    dead_message,
    job_message,
    message_key,
)

log = logging.getLogger("uvicorn.error")
_pending: ContextVar[list[tuple[str, str, str]] | None] = ContextVar(
    "job_publish",
    default=None,
)
_pending_clauses: ContextVar[list[tuple[str, str]] | None] = ContextVar(
    "clause_publish",
    default=None,
)


def note_job_publish(company_id: str, job_id: str, object_key: str) -> None:
    """Remember a message until the open transaction commits."""
    if not (object_key or "").strip():
        return
    pending = _pending.get()
    if pending is None:
        publish_job(company_id, job_id, object_key)
        return
    pending.append((company_id, job_id, object_key))


def note_clause_publish(company_id: str, job_id: str) -> None:
    """Remember a clause message until the open transaction commits."""
    company_id = (company_id or "").strip()
    job_id = (job_id or "").strip()
    if not company_id or not job_id:
        return
    pending = _pending_clauses.get()
    if pending is None:
        publish_clause(company_id, job_id)
        return
    pending.append((company_id, job_id))


def begin_publish_batch() -> object:
    """Start the message lists for one database transaction."""
    return _pending.set([]), _pending_clauses.set([])


def finish_publish_batch(token: object, *, committed: bool) -> None:
    """Send the remembered messages only after the commit succeeds."""
    job_token, clause_token = token
    pending = _pending.get() or []
    clauses = _pending_clauses.get() or []
    _pending.reset(job_token)
    _pending_clauses.reset(clause_token)
    if not committed:
        return
    for company_id, job_id, object_key in pending:
        publish_job(company_id, job_id, object_key)
    for company_id, job_id in clauses:
        publish_clause(company_id, job_id)


def publish_clause(company_id: str, job_id: str) -> bool:
    """Send one clause message. The clause text is not included."""
    servers = (os.getenv("KAFKA_BOOTSTRAP_SERVERS") or "").strip()
    if not servers:
        return False
    try:
        message = clause_message(company_id, job_id)
    except ValueError:
        return False
    try:
        producer = _producer(servers)
        producer.send(CLAUSE_TOPIC, key=message["job_id"], value=message)
        producer.flush(timeout=5)
    except Exception:
        log.exception("publish failed %s", job_id)
        return False
    log.info("published %s", job_id)
    return True


def publish_job(company_id: str, job_id: str, object_key: str) -> bool:
    """Send one message. Return False when Kafka is not configured or is down."""
    servers = (os.getenv("KAFKA_BOOTSTRAP_SERVERS") or "").strip()
    if not servers:
        return False
    try:
        message = job_message(company_id, job_id, object_key)
    except ValueError:
        return False
    try:
        producer = _producer(servers)
        producer.send(TOPIC, key=message_key(message), value=message)
        producer.flush(timeout=5)
    except Exception:
        log.exception("publish failed %s", job_id)
        return False
    log.info("published %s", job_id)
    return True


def publish_dead(company_id: str, job_id: str, object_key: str) -> bool | None:
    """Copy one failed job onto the dead-letter topic. The page does not read it.

    None means Kafka is not configured. False means the copy did not land.
    """
    servers = (os.getenv("KAFKA_BOOTSTRAP_SERVERS") or "").strip()
    if not servers:
        return None
    try:
        message = dead_message(company_id, job_id, object_key)
    except ValueError:
        return False
    try:
        producer = _producer(servers)
        producer.send(DEAD_TOPIC, key=message["job_id"], value=message)
        producer.flush(timeout=5)
    except Exception:
        log.exception("dead letter failed %s", job_id)
        return False
    log.info("dead %s", job_id)
    return True


def _producer(servers: str):
    from kafka import KafkaProducer

    return KafkaProducer(
        bootstrap_servers=[item.strip() for item in servers.split(",") if item.strip()],
        key_serializer=lambda key: key.encode("utf-8"),
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
        acks="all",
        retries=3,
    )
