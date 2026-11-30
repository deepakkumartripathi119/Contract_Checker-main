"""The Kafka job message.

`contract-checker-jobs` has two partitions. The record key is the job id, so
a company's contracts can run at the same time. The value carries the
company, the job, and the file key. It does not carry the PDF.

A pasted clause uses `contract-checker-clauses`, also two partitions. That
value carries the company and the job. The clause text stays on the job row.
"""

from __future__ import annotations

TOPIC = "contract-checker-jobs"
CLAUSE_TOPIC = "contract-checker-clauses"
DEAD_TOPIC = "contract-checker-jobs-dead"
PARTITIONS = 2
_FIELDS = ("company_id", "job_id", "object_key")


def job_message(company_id: str, job_id: str, object_key: str) -> dict[str, str]:
    """The three fields a later producer is allowed to send."""
    message = {
        "company_id": (company_id or "").strip(),
        "job_id": (job_id or "").strip(),
        "object_key": (object_key or "").strip(),
    }
    if not all(message.values()):
        raise ValueError("A job message needs a company, a job, and a file key")
    return message


def dead_message(company_id: str, job_id: str, object_key: str) -> dict[str, str]:
    """The dead-letter copy. The file key may be empty. The PDF is not included."""
    message = {
        "company_id": (company_id or "").strip(),
        "job_id": (job_id or "").strip(),
        "object_key": (object_key or "").strip(),
    }
    if not message["company_id"] or not message["job_id"]:
        raise ValueError("A dead-letter message needs a company and a job")
    return message


def clause_message(company_id: str, job_id: str) -> dict[str, str]:
    """The two fields a clause message is allowed to send. The text is not one of them."""
    message = {
        "company_id": (company_id or "").strip(),
        "job_id": (job_id or "").strip(),
    }
    if not all(message.values()):
        raise ValueError("A clause message needs a company and a job")
    return message


def message_key(message: dict[str, str]) -> str:
    """The Kafka record key. Partitions are stamped from the job id."""
    return job_message(
        message.get("company_id", ""),
        message.get("job_id", ""),
        message.get("object_key", ""),
    )["job_id"]
