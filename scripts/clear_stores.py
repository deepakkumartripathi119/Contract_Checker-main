"""Clear the checker's stored data.

This removes rows in the application database, keys in the configured Redis
database, and objects in the configured bucket. It does not delete the bucket,
the sample files in data/, or the database tables themselves.

Run it inside the API container, which already has the database, Redis, and
bucket settings:

    docker exec -e PYTHONPATH=/app -w /app contract-checker-api-1 python scripts/clear_stores.py --yes
"""

from __future__ import annotations

import os
import sys

from sqlalchemy import create_engine, text


def _database_url() -> str:
    url = (os.getenv("DATABASE_URL") or "").strip()
    if not url:
        raise RuntimeError("DATABASE_URL is not set. Run this inside the API container.")
    return url


def _redis_url() -> str:
    url = (os.getenv("REDIS_URL") or "").strip()
    if not url:
        raise RuntimeError("REDIS_URL is not set. Run this inside the API container.")
    return url


def _bucket_settings() -> tuple[str, str, str, str, str]:
    bucket = (os.getenv("S3_BUCKET") or "").strip()
    endpoint = (os.getenv("S3_ENDPOINT_URL") or "").strip()
    access_key = os.getenv("S3_ACCESS_KEY_ID") or ""
    secret_key = os.getenv("S3_SECRET_ACCESS_KEY") or ""
    region = (os.getenv("S3_REGION") or "us-east-1").strip()
    if not bucket or not endpoint:
        raise RuntimeError("S3_BUCKET and S3_ENDPOINT_URL are not set. Run this inside the API container.")
    return bucket, endpoint, access_key, secret_key, region


def database_tables(connection) -> list[str]:
    """Public tables that hold checker data. The migration version table stays."""
    rows = connection.execute(text(
        """
        SELECT tablename
        FROM pg_tables
        WHERE schemaname = 'public' AND tablename <> 'alembic_version'
        ORDER BY tablename
        """
    ))
    return [row[0] for row in rows]


def clear_database() -> list[tuple[str, int]]:
    engine = create_engine(_database_url())
    try:
        with engine.begin() as connection:
            names = database_tables(connection)
            counts = []
            for name in names:
                count = connection.execute(text(f'SELECT count(*) FROM "{name}"')).scalar()
                counts.append((name, int(count or 0)))
            if names:
                quoted = ", ".join(f'"{name}"' for name in names)
                connection.execute(text(
                    f"TRUNCATE {quoted} RESTART IDENTITY CASCADE"
                ))
        return counts
    finally:
        engine.dispose()


def clear_redis() -> int:
    import redis

    client = redis.Redis.from_url(_redis_url(), decode_responses=True)
    before = int(client.dbsize())
    client.flushdb()
    return before


def clear_bucket() -> int:
    import boto3
    from botocore.config import Config

    bucket, endpoint, access_key, secret_key, region = _bucket_settings()
    client = boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=region,
        config=Config(s3={"addressing_style": "path"}),
    )
    removed = 0
    token = None
    while True:
        page = client.list_objects_v2(Bucket=bucket, **({"ContinuationToken": token} if token else {}))
        keys = [item["Key"] for item in page.get("Contents", [])]
        if keys:
            client.delete_objects(
                Bucket=bucket,
                Delete={"Objects": [{"Key": key} for key in keys]},
            )
            removed += len(keys)
        if not page.get("IsTruncated"):
            break
        token = page.get("NextContinuationToken")
    return removed


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--yes" not in args:
        print("This clears the database, Redis, and the bucket.")
        print("Run again with --yes to do it.")
        return 2
    tables = clear_database()
    for name, count in tables:
        print(f"database {name}: {count} rows removed")
    if not tables:
        print("database: no tables")
    print(f"redis: {clear_redis()} keys removed")
    print(f"bucket: {clear_bucket()} objects removed")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1) from exc
