"""One persistent JPL request lease and a bounded exact-query response cache."""
from __future__ import annotations

from datetime import datetime, timedelta
from uuid import uuid4

from ..database import Database

# Application limits, not a claim about a JPL update schedule or scientific accuracy.
CACHE_TTL = timedelta(hours=24)
CACHE_MAX_ENTRIES = 128
CACHE_MAX_BYTES = 16 * 1024 * 1024
MIN_FAILURE_BACKOFF = timedelta(minutes=15)
REQUEST_SPACING = timedelta(seconds=1)

SCHEMA = """
CREATE TABLE IF NOT EXISTS jpl_request_guard (
    provider_id TEXT PRIMARY KEY,
    state TEXT NOT NULL CHECK(state IN ('ready', 'in_progress', 'stopped')),
    attempt_id TEXT, api TEXT, changed_at_utc TEXT,
    reason TEXT, failure_code TEXT, http_status INTEGER,
    retry_not_before_utc TEXT, next_request_at_utc TEXT
);
CREATE TABLE IF NOT EXISTS jpl_response_cache (
    cache_key TEXT PRIMARY KEY, api TEXT NOT NULL, api_version TEXT NOT NULL,
    fetched_at_utc TEXT NOT NULL, expires_at_utc TEXT NOT NULL, payload_json BLOB NOT NULL
);
"""


class JplRequestError(RuntimeError):
    """Only application-authored messages may enter persisted/API diagnostics."""
    def __init__(self, code: str, message: str, http_status: int | None = None,
                 retry_at: datetime | None = None):
        super().__init__(message)
        self.code = code
        self.http_status = http_status
        self.retry_at = retry_at


class JplRequestStore:
    def __init__(self, database: Database):
        self.database = database

    def initialize(self):
        with self.database.connect() as connection:
            connection.executescript(SCHEMA)
            connection.execute(
                "INSERT OR IGNORE INTO jpl_request_guard(provider_id,state) VALUES ('jpl-ssd','ready')",
            )

    def status(self) -> dict:
        with self.database.connect() as connection:
            guard = dict(connection.execute("SELECT * FROM jpl_request_guard WHERE provider_id='jpl-ssd'").fetchone())
            size = connection.execute("SELECT COUNT(*), COALESCE(SUM(LENGTH(payload_json)),0) FROM jpl_response_cache").fetchone()
        return {"guard": guard, "cached_responses": size[0], "cached_payload_bytes": size[1]}

    def cached(self, key: str, now: datetime) -> bytes | None:
        with self.database.connect() as connection:
            row = connection.execute(
                "SELECT payload_json,expires_at_utc FROM jpl_response_cache WHERE cache_key=?", (key,),
            ).fetchone()
        return row[0] if row and datetime.fromisoformat(row[1]) > now else None

    def claim(self, api: str, now: datetime) -> tuple[str, float]:
        attempt = str(uuid4())
        with self.database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT * FROM jpl_request_guard WHERE provider_id='jpl-ssd'").fetchone()
            if row["state"] != "ready":
                raise JplRequestError("guarded", "JPL refresh is stopped or already in progress; inspect jpl-refresh-status.")
            if row["retry_not_before_utc"] and datetime.fromisoformat(row["retry_not_before_utc"]) > now:
                raise JplRequestError("backoff", "JPL refresh backoff has not elapsed; no request was sent.")
            delay = 0.0
            if row["next_request_at_utc"]:
                delay = max(0.0, (datetime.fromisoformat(row["next_request_at_utc"]) - now).total_seconds())
                if delay > REQUEST_SPACING.total_seconds():
                    raise JplRequestError("clock", "JPL request clock moved backward; wait for the recorded request time.")
            connection.execute("""
                UPDATE jpl_request_guard SET state='in_progress',attempt_id=?,api=?,changed_at_utc=?,
                    reason='Request is active or interrupted; stop workers before recovery.',
                    failure_code=NULL,http_status=NULL WHERE provider_id='jpl-ssd'
                """, (attempt, api, now.isoformat()))
        return attempt, delay

    def assert_active(self, attempt: str):
        with self.database.connect() as connection:
            if not connection.execute(
                "SELECT 1 FROM jpl_request_guard WHERE state='in_progress' AND attempt_id=?", (attempt,),
            ).fetchone():
                raise JplRequestError("superseded", "JPL request lease changed; stale work was discarded.")

    def succeed(self, attempt: str, key: str, api: str, api_version: str, raw: bytes, now: datetime):
        with self.database.connect() as connection:
            result = connection.execute("""
                UPDATE jpl_request_guard SET state='ready',attempt_id=NULL,api=NULL,changed_at_utc=?,
                    reason=NULL,failure_code=NULL,http_status=NULL,retry_not_before_utc=NULL,next_request_at_utc=?
                WHERE provider_id='jpl-ssd' AND state='in_progress' AND attempt_id=?
                """, (now.isoformat(), (now + REQUEST_SPACING).isoformat(), attempt))
            if result.rowcount != 1:
                raise JplRequestError("superseded", "JPL request lease changed; stale response was discarded.")
            connection.execute("""
                INSERT OR REPLACE INTO jpl_response_cache VALUES (?, ?, ?, ?, ?, ?)
                """, (key, api, api_version, now.isoformat(), (now + CACHE_TTL).isoformat(), raw))
            # Oldest-first eviction bounds storage even for many distinct clock epochs.
            rows = connection.execute(
                "SELECT cache_key,LENGTH(payload_json) FROM jpl_response_cache ORDER BY fetched_at_utc DESC,cache_key",
            ).fetchall()
            total = 0
            for index, row in enumerate(rows):
                total += row[1]
                if index >= CACHE_MAX_ENTRIES or total > CACHE_MAX_BYTES:
                    connection.execute("DELETE FROM jpl_response_cache WHERE cache_key=?", (row[0],))

    def fail(self, attempt: str, error: JplRequestError, now: datetime):
        retry = max(now + MIN_FAILURE_BACKOFF, error.retry_at or now)
        with self.database.connect() as connection:
            connection.execute("""
                UPDATE jpl_request_guard SET state='stopped',changed_at_utc=?,reason=?,failure_code=?,
                    http_status=?,retry_not_before_utc=?
                WHERE provider_id='jpl-ssd' AND state='in_progress' AND attempt_id=?
                """, (now.isoformat(), str(error)[:500], error.code, error.http_status, retry.isoformat(), attempt))

    def resume(self, attempt: str, now: datetime):
        with self.database.connect() as connection:
            result = connection.execute("""
                UPDATE jpl_request_guard SET state='ready',attempt_id=NULL,api=NULL,changed_at_utc=?,
                    reason=NULL,failure_code=NULL,http_status=NULL
                WHERE provider_id='jpl-ssd' AND state!='ready' AND attempt_id=?
                """, (now.isoformat(), attempt))
            if result.rowcount != 1:
                raise ValueError("JPL attempt changed or is already ready; inspect jpl-refresh-status again.")
        # Never erase Retry-After/backoff or pacing, and never dispatch a request.
        return self.status()
