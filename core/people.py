"""A person belongs to a company. Policy data stays on the company id."""

from __future__ import annotations

import sqlite3
import uuid

from core.jobs import _Engine, _sqlite_path, _uses_postgres


def ensure_people_table() -> None:
    if _uses_postgres():
        from sqlalchemy import text

        with _Engine() as engine, engine.begin() as connection:
            connection.execute(text(
                """
                CREATE TABLE IF NOT EXISTS people (
                    person_id TEXT PRIMARY KEY,
                    org_id TEXT NOT NULL,
                    email TEXT NOT NULL DEFAULT '',
                    name TEXT NOT NULL DEFAULT '',
                    provider TEXT NOT NULL,
                    provider_subject TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    UNIQUE (provider, provider_subject)
                )
                """
            ))
        return
    connection = sqlite3.connect(_sqlite_path())
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS people (
                person_id TEXT PRIMARY KEY,
                org_id TEXT NOT NULL,
                email TEXT NOT NULL DEFAULT '',
                name TEXT NOT NULL DEFAULT '',
                provider TEXT NOT NULL,
                provider_subject TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE (provider, provider_subject)
            )
            """
        )
        connection.commit()
    finally:
        connection.close()


def person_by_provider(provider: str, subject: str) -> dict | None:
    if not provider or not subject:
        return None
    ensure_people_table()
    if _uses_postgres():
        from sqlalchemy import text

        with _Engine() as engine, engine.begin() as connection:
            row = connection.execute(
                text(
                    """
                    SELECT person_id, org_id, email, name, provider, provider_subject
                    FROM people
                    WHERE provider = :provider AND provider_subject = :subject
                    """
                ),
                {"provider": provider, "subject": subject},
            ).mappings().first()
        return dict(row) if row else None
    connection = sqlite3.connect(_sqlite_path())
    connection.row_factory = sqlite3.Row
    try:
        row = connection.execute(
            """
            SELECT person_id, org_id, email, name, provider, provider_subject
            FROM people
            WHERE provider = ? AND provider_subject = ?
            """,
            (provider, subject),
        ).fetchone()
    finally:
        connection.close()
    return dict(row) if row else None


def remember_person(org_id: str, email: str, name: str, provider: str, subject: str) -> dict:
    """Store this provider identity on the company. The same identity is not stored twice."""
    existing = person_by_provider(provider, subject)
    if existing is not None:
        if existing["org_id"] != org_id:
            raise ValueError("This sign-in is already used by another company")
        return existing
    ensure_people_table()
    person_id = str(uuid.uuid4())
    if _uses_postgres():
        from sqlalchemy import text

        with _Engine() as engine, engine.begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO people (person_id, org_id, email, name, provider, provider_subject)
                    VALUES (:person_id, :org_id, :email, :name, :provider, :subject)
                    """
                ),
                {
                    "person_id": person_id,
                    "org_id": org_id,
                    "email": email or "",
                    "name": name or "",
                    "provider": provider,
                    "subject": subject,
                },
            )
    else:
        connection = sqlite3.connect(_sqlite_path())
        try:
            connection.execute(
                """
                INSERT INTO people (person_id, org_id, email, name, provider, provider_subject)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (person_id, org_id, email or "", name or "", provider, subject),
            )
            connection.commit()
        finally:
            connection.close()
    return {
        "person_id": person_id,
        "org_id": org_id,
        "email": email or "",
        "name": name or "",
        "provider": provider,
        "provider_subject": subject,
    }
