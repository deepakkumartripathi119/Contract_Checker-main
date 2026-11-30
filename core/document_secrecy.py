"""Lock a company's documents so a database copy cannot be read.

The login token is not the key. The password opens the key. The browser
sends the key with a preview or a check. The opened text is not written back.
"""

from __future__ import annotations

import base64
import contextvars
import hashlib
import os
import sqlite3
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_PREFIX = b"ENC1"
_TEXT_PREFIX = "ENC1:"
_KEY = contextvars.ContextVar("document_key", default=None)
_ROUNDS = 200_000


def enabled() -> bool:
    """The lock stays off until a process sets DOCUMENT_SECRECY=1."""
    return os.getenv("DOCUMENT_SECRECY", "0").strip().lower() not in {"", "0", "false", "no"}


def set_document_key(key: bytes | None):
    return _KEY.set(key)


def reset_document_key(token) -> None:
    _KEY.reset(token)


def current_document_key() -> bytes | None:
    return _KEY.get()


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64_decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def encode_document_key(key: bytes) -> str:
    return _b64(key)


def decode_document_key(value: str) -> bytes:
    try:
        key = _b64_decode(value)
    except Exception as exc:
        raise ValueError("Document key is required") from exc
    if len(key) != 32:
        raise ValueError("Document key is required")
    return key


def _aad(purpose: str) -> bytes:
    return purpose.encode("utf-8")


def seal(key: bytes, plaintext: bytes, purpose: str) -> bytes:
    nonce = os.urandom(12)
    body = AESGCM(key).encrypt(nonce, plaintext, _aad(purpose))
    return _PREFIX + nonce + body


def open_seal(key: bytes, blob: bytes, purpose: str) -> bytes:
    if not blob.startswith(_PREFIX) or len(blob) < 16:
        raise ValueError("Document seal is not valid")
    try:
        return AESGCM(key).decrypt(blob[4:16], blob[16:], _aad(purpose))
    except Exception as exc:
        raise ValueError("Document seal is not valid") from exc


def seal_text(key: bytes, text: str, purpose: str) -> str:
    if not enabled():
        return text
    locked = seal(key, text.encode("utf-8"), purpose)
    return _TEXT_PREFIX + base64.urlsafe_b64encode(locked).decode("ascii").rstrip("=")


def open_text(key: bytes | None, stored: str, purpose: str) -> str:
    if not stored.startswith(_TEXT_PREFIX):
        return stored
    if not key:
        raise ValueError("Document key is required")
    encoded = stored[len(_TEXT_PREFIX):]
    padding = "=" * (-len(encoded) % 4)
    raw = base64.urlsafe_b64decode(encoded + padding)
    return open_seal(key, raw, purpose).decode("utf-8")


def protect_field(text: str, purpose: str) -> str:
    if not enabled():
        return text
    key = current_document_key()
    if key is None:
        raise ValueError("Document key is required")
    return seal_text(key, text, purpose)


def reveal_field(text: str, purpose: str) -> str:
    if not text.startswith(_TEXT_PREFIX):
        return text
    return open_text(current_document_key(), text, purpose)


def protect_bytes(plaintext: bytes, purpose: str) -> bytes:
    key = current_document_key()
    if not enabled() or key is None:
        return plaintext
    return seal(key, plaintext, purpose)


def reveal_bytes(blob: bytes, purpose: str) -> bytes:
    if not blob.startswith(_PREFIX):
        return blob
    key = current_document_key()
    if key is None:
        raise ValueError("Document key is required")
    return open_seal(key, blob, purpose)


def read_stored(object_key: str) -> bytes:
    """Read one stored file. A sealed file opens only with the company key."""
    from core.object_store import get_object_store

    raw = get_object_store().get(object_key)
    org_id = object_key.split("/", 1)[0]
    return reveal_bytes(raw, f"file|{org_id}")


def create_document_key(password: str, org_id: str) -> tuple[str, str, bytes]:
    """Lock a new data key with the password. The raw key is not stored."""
    salt = os.urandom(16)
    data_key = os.urandom(32)
    wrap = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ROUNDS, dklen=32)
    locked = seal(wrap, data_key, f"document-key|{org_id}")
    return salt.hex(), _b64(locked), data_key


def relock_document_key(password: str, org_id: str, data_key: bytes) -> tuple[str, str]:
    """Lock an existing data key with a new password."""
    salt = os.urandom(16)
    wrap = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ROUNDS, dklen=32)
    locked = seal(wrap, data_key, f"document-key|{org_id}")
    return salt.hex(), _b64(locked)


_opened = contextvars.ContextVar("opened_document_key", default="")


def publish_opened_key(key: bytes) -> None:
    _opened.set(encode_document_key(key))


def take_opened_key() -> str:
    value = _opened.get()
    _opened.set("")
    return value


def unlock_document_key(password: str, org_id: str, salt_hex: str, locked: str) -> bytes:
    wrap = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        _ROUNDS,
        dklen=32,
    )
    return open_seal(wrap, _b64_decode(locked), f"document-key|{org_id}")


_JOB_KEY_TTL_SECONDS = 60 * 60 * 24


def _job_key_in_redis() -> bool:
    """The compose API and worker share Redis. A laptop SQLite run keeps the file."""
    return os.getenv("CACHE_BACKEND", "sqlite").strip().lower() == "redis"


def _job_key_name(job_id: str) -> str:
    return f"cc:jobkey:{job_id}"


def _redis_client():
    import redis

    return redis.Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)


def _key_db() -> sqlite3.Connection:
    path = os.getenv("JOB_KEY_PATH")
    if not path:
        root = os.getenv("OBJECT_STORE_PATH") or os.getenv("SQLITE_DB_PATH") or "."
        path = str(Path(root).parent / "job_keys.db")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS job_keys (
            job_id TEXT PRIMARY KEY,
            document_key TEXT NOT NULL
        )
        """
    )
    return connection


def remember_job_key(job_id: str) -> None:
    """Hold the key until this job finishes. It is not stored on the job row."""
    key = current_document_key()
    if not enabled() or key is None or not job_id:
        return
    encoded = encode_document_key(key)
    if _job_key_in_redis():
        _redis_client().set(_job_key_name(job_id), encoded, ex=_JOB_KEY_TTL_SECONDS)
        return
    connection = _key_db()
    try:
        connection.execute(
            "INSERT OR REPLACE INTO job_keys (job_id, document_key) VALUES (?, ?)",
            (job_id, encoded),
        )
        connection.commit()
    finally:
        connection.close()


def load_job_key(job_id: str) -> bytes | None:
    if _job_key_in_redis():
        encoded = _redis_client().get(_job_key_name(job_id))
        if not encoded:
            return None
        return decode_document_key(encoded)
    connection = _key_db()
    try:
        row = connection.execute(
            "SELECT document_key FROM job_keys WHERE job_id = ?",
            (job_id,),
        ).fetchone()
    finally:
        connection.close()
    if row is None:
        return None
    return decode_document_key(row[0])


def forget_job_key(job_id: str) -> None:
    if _job_key_in_redis():
        _redis_client().delete(_job_key_name(job_id))
        return
    connection = _key_db()
    try:
        connection.execute("DELETE FROM job_keys WHERE job_id = ?", (job_id,))
        connection.commit()
    finally:
        connection.close()
