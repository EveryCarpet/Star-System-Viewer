"""Persistent metadata, OMM records and upstream request cooldowns in SQLite."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from ..database import Database
from .public_catalog_provider import (
    CatalogRecord, CatalogRevision, PublicDownload, PROVIDER_ID, SATCAT_URL,
    MAX_TLE_GROUP_BYTES, tle_group_url, csv_group_url,
)
from .satellite_owners import satcat_owner_identity

SCHEMA = """
CREATE TABLE IF NOT EXISTS public_catalog (
    catalog_id TEXT PRIMARY KEY, name TEXT NOT NULL, object_type TEXT NOT NULL,
    activity TEXT NOT NULL, owner_code TEXT, orbit_center TEXT, data_status_code TEXT,
    search_text TEXT NOT NULL, record_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS public_catalog_filters
    ON public_catalog(orbit_center, object_type, activity, catalog_id);
CREATE INDEX IF NOT EXISTS public_catalog_owner ON public_catalog(owner_code);
CREATE TABLE IF NOT EXISTS public_catalog_downloads (
    resource TEXT PRIMARY KEY, attempted_at_utc TEXT, next_attempt_at_utc TEXT,
    ingested_at_utc TEXT, source_updated_at_utc TEXT, source_url TEXT, error TEXT
);
CREATE TABLE IF NOT EXISTS public_earth_elements (
    catalog_id TEXT PRIMARY KEY, elements_json TEXT
);
CREATE TABLE IF NOT EXISTS public_catalog_refresh_guard (
    provider_id TEXT PRIMARY KEY,
    state TEXT NOT NULL CHECK(state IN ('ready', 'in_progress', 'stopped')),
    attempt_id TEXT, resource TEXT, changed_at_utc TEXT,
    reason TEXT, failure_code TEXT, http_status INTEGER
);
CREATE TABLE IF NOT EXISTS public_catalog_update_check (
    resource TEXT PRIMARY KEY CHECK(resource='satcat'),
    checked_at_utc TEXT NOT NULL, advertised_updated_at_utc TEXT NOT NULL,
    advertised_size_bytes INTEGER NOT NULL,
    outcome TEXT NOT NULL CHECK(outcome IN ('updated', 'unchanged', 'upstream_older'))
);
CREATE TABLE IF NOT EXISTS legacy_satellite_groups (
    resource TEXT PRIMARY KEY CHECK(resource IN (
        'gp:group:stations', 'gp:group:visual', 'gp:group:weather',
        'gp:group:gps-ops', 'gp:group:geo', 'gp:group:science'
    )),
    content BLOB NOT NULL CHECK(length(content) <= 4194304)
);
CREATE TABLE IF NOT EXISTS satellite_csv_groups (
    resource TEXT PRIMARY KEY, content BLOB NOT NULL CHECK(length(content) <= 4194304)
);
"""


class PublicCatalogRepository:
    def __init__(self, database: Database):
        self.database = database

    def initialize(self):
        with self.database.connect() as connection:
            connection.executescript(SCHEMA)
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT 1 FROM public_catalog_refresh_guard WHERE provider_id=?", (PROVIDER_ID,),
            ).fetchone()
            if not existing:
                # Do not silently resume an unresolved failure from a pre-guard cache.
                failed = connection.execute(
                    "SELECT resource FROM public_catalog_downloads WHERE error IS NOT NULL ORDER BY resource LIMIT 1",
                ).fetchone()
                connection.execute(
                    "INSERT INTO public_catalog_refresh_guard VALUES (?, ?, ?, ?, ?, ?, ?, NULL)",
                    (PROVIDER_ID, "stopped" if failed else "ready", str(uuid4()) if failed else None,
                     failed[0] if failed else None, datetime.now(timezone.utc).isoformat(),
                     "Previous refresh failed; operator review is required." if failed else None,
                     "previous_failure" if failed else None),
                )

    def refresh_status(self) -> dict:
        with self.database.connect() as connection:
            row = connection.execute(
                "SELECT * FROM public_catalog_refresh_guard WHERE provider_id=?", (PROVIDER_ID,),
            ).fetchone()
        return dict(row)

    def resume_refresh(self, attempt_id: str, now: datetime) -> dict:
        # Terminal-only, after review and stopping refresh workers. Matching the
        # attempt prevents an old recovery command from clearing a newer failure.
        with self.database.connect() as connection:
            result = connection.execute("""
                UPDATE public_catalog_refresh_guard
                SET state='ready', attempt_id=NULL, resource=NULL, changed_at_utc=?,
                    reason=NULL, failure_code=NULL, http_status=NULL
                WHERE provider_id=? AND state!='ready' AND attempt_id=?
                """, (now.isoformat(), PROVIDER_ID, attempt_id))
            if result.rowcount != 1:
                raise ValueError("Refresh attempt changed or is already ready; inspect catalog-refresh-status again.")
        # Per-resource errors/cooldowns are deliberately retained until success.
        return self.refresh_status()

    def download_status(self, resource: str) -> dict:
        with self.database.connect() as connection:
            row = connection.execute("SELECT * FROM public_catalog_downloads WHERE resource=?", (resource,)).fetchone()
        return dict(row) if row else {"resource": resource}

    def catalog_update_status(self) -> dict:
        with self.database.connect() as connection:
            row = connection.execute("SELECT * FROM public_catalog_update_check WHERE resource='satcat'").fetchone()
        return dict(row) if row else {"resource": "satcat"}

    def catalog_is_current(self, revision: CatalogRevision, attempt_id: str) -> bool:
        with self.database.connect() as connection:
            self._require_catalog_claim(connection, attempt_id)
            current = connection.execute(
                "SELECT source_updated_at_utc, source_url FROM public_catalog_downloads WHERE resource='satcat'",
            ).fetchone()
            populated = connection.execute("SELECT 1 FROM public_catalog LIMIT 1").fetchone()
        return bool(populated and current and current["source_url"] == SATCAT_URL
                    and current["source_updated_at_utc"]
                    and datetime.fromisoformat(current["source_updated_at_utc"]) >= revision.source_updated_at_utc)

    def _require_catalog_claim(self, connection, attempt_id: str):
        row = connection.execute("""
            SELECT 1 FROM public_catalog_refresh_guard
            WHERE provider_id=? AND state='in_progress' AND resource='satcat' AND attempt_id=?
            """, (PROVIDER_ID, attempt_id)).fetchone()
        if not row:
            raise ValueError("Refresh claim no longer active; stale response was discarded.")

    def _record_catalog_check(self, connection, revision: CatalogRevision, now: datetime, outcome: str):
        connection.execute("""
            INSERT INTO public_catalog_update_check VALUES ('satcat', ?, ?, ?, ?)
            ON CONFLICT(resource) DO UPDATE SET
                checked_at_utc=excluded.checked_at_utc,
                advertised_updated_at_utc=excluded.advertised_updated_at_utc,
                advertised_size_bytes=excluded.advertised_size_bytes, outcome=excluded.outcome
            """, (now.isoformat(), revision.source_updated_at_utc.isoformat(), revision.size_bytes, outcome))

    def finish_unchanged_catalog(self, revision: CatalogRevision, now: datetime, attempt_id: str):
        with self.database.connect() as connection:
            self._finish_claim(connection, "satcat", attempt_id, now)
            current = connection.execute(
                "SELECT source_updated_at_utc FROM public_catalog_downloads WHERE resource='satcat'",
            ).fetchone()
            outcome = ("upstream_older" if datetime.fromisoformat(current[0]) > revision.source_updated_at_utc
                       else "unchanged")
            self._record_catalog_check(connection, revision, now, outcome)
            # Checking a revision is not ingestion: preserve the actual source and
            # successful catalog-ingestion times, and all previously cached rows.
            connection.execute("UPDATE public_catalog_downloads SET error=NULL WHERE resource='satcat'")

    def claim_download(self, resource: str, now: datetime, interval: timedelta) -> str | None:
        # One persistent lease for catalog + GP, across services/processes sharing
        # this DB. A crash leaves it closed until an operator confirms recovery.
        attempt_id = str(uuid4())
        with self.database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            guard = connection.execute(
                "SELECT state FROM public_catalog_refresh_guard WHERE provider_id=?", (PROVIDER_ID,),
            ).fetchone()
            if not guard or guard["state"] != "ready":
                return None
            claims = [(resource, interval)]
            if resource.startswith("gp:"):
                claims.append(("gp-pacing", timedelta(seconds=2)))
            for key, _ in claims:
                previous = connection.execute(
                    "SELECT next_attempt_at_utc FROM public_catalog_downloads WHERE resource=?", (key,),
                ).fetchone()
                if previous and previous[0] and datetime.fromisoformat(previous[0]) > now:
                    return None
            for key, delay in claims:
                connection.execute("""
                    INSERT INTO public_catalog_downloads(resource, attempted_at_utc, next_attempt_at_utc)
                    VALUES (?, ?, ?) ON CONFLICT(resource) DO UPDATE SET
                    attempted_at_utc=excluded.attempted_at_utc, next_attempt_at_utc=excluded.next_attempt_at_utc
                    """, (key, now.isoformat(), (now + delay).isoformat()))
            connection.execute("""
                UPDATE public_catalog_refresh_guard
                SET state='in_progress', attempt_id=?, resource=?, changed_at_utc=?,
                    reason='Refresh is in progress or was interrupted. Do not resume while a worker is active.',
                    failure_code=NULL, http_status=NULL WHERE provider_id=?
                """, (attempt_id, resource, now.isoformat(), PROVIDER_ID))
        return attempt_id

    def record_failure(self, resource: str, attempt_id: str, now: datetime,
                       message: str, failure_code: str, http_status: int | None):
        with self.database.connect() as connection:
            result = connection.execute("""
                UPDATE public_catalog_refresh_guard
                SET state='stopped', changed_at_utc=?, reason=?, failure_code=?, http_status=?
                WHERE provider_id=? AND state='in_progress' AND attempt_id=? AND resource=?
                """, (now.isoformat(), message[:500], failure_code, http_status, PROVIDER_ID, attempt_id, resource))
            if result.rowcount:
                connection.execute("UPDATE public_catalog_downloads SET error=? WHERE resource=?", (message[:500], resource))

    def _finish_claim(self, connection, resource: str, attempt_id: str, now: datetime):
        result = connection.execute("""
            UPDATE public_catalog_refresh_guard
            SET state='ready', attempt_id=NULL, resource=NULL, changed_at_utc=?,
                reason=NULL, failure_code=NULL, http_status=NULL
            WHERE provider_id=? AND state='in_progress' AND attempt_id=? AND resource=?
            """, (now.isoformat(), PROVIDER_ID, attempt_id, resource))
        if result.rowcount != 1:
            raise ValueError("Refresh claim no longer active; stale response was discarded.")

    def _record_success(self, connection, resource: str, download: PublicDownload, now: datetime):
        connection.execute("""
            UPDATE public_catalog_downloads SET ingested_at_utc=?, source_updated_at_utc=?, source_url=?, error=NULL
            WHERE resource=?
            """, (now.isoformat(), download.source_updated_at_utc.isoformat() if download.source_updated_at_utc else None,
                  download.source_url, resource))

    def replace_catalog(self, records: list[CatalogRecord], download: PublicDownload, now: datetime, attempt_id: str,
                        revision: CatalogRevision | None = None):
        rows = []
        for record in records:
            owner = satcat_owner_identity(record.owner_code) if record.owner_code else None
            search = " ".join(str(part or "") for part in (
                record.catalog_id, record.name, record.international_designator, record.owner_code,
                owner.name if owner else None, record.object_type, record.activity,
            )).casefold()
            rows.append((record.catalog_id, record.name, record.object_type, record.activity,
                         record.owner_code, record.orbit_center, record.data_status_code, search,
                         record.model_dump_json()))
        with self.database.connect() as connection:
            self._finish_claim(connection, "satcat", attempt_id, now)
            connection.execute("DELETE FROM public_catalog")
            connection.executemany("INSERT INTO public_catalog VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
            self._record_success(connection, "satcat", download, now)
            if revision is not None:
                self._record_catalog_check(connection, revision, now, "updated")

    def put_elements(self, identifier: str, elements_json: str | None, download: PublicDownload, now: datetime, attempt_id: str):
        with self.database.connect() as connection:
            self._finish_claim(connection, f"gp:{identifier}", attempt_id, now)
            connection.execute("""
                INSERT INTO public_earth_elements VALUES (?, ?) ON CONFLICT(catalog_id)
                DO UPDATE SET elements_json=excluded.elements_json
                """, (identifier, elements_json))
            self._record_success(connection, f"gp:{identifier}", download, now)

    def get_elements(self, identifier: str) -> str | None:
        with self.database.connect() as connection:
            row = connection.execute("SELECT elements_json FROM public_earth_elements WHERE catalog_id=?", (identifier,)).fetchone()
        return row[0] if row else None

    def get_tle_group(self, group: str) -> dict | None:
        tle_group_url(group)  # Fixed allowlist, also used for download URLs.
        with self.database.connect() as connection:
            row = connection.execute("""
                SELECT g.content, d.ingested_at_utc, d.source_url
                FROM legacy_satellite_groups g
                JOIN public_catalog_downloads d ON d.resource=g.resource
                WHERE g.resource=?
                """, (f"gp:group:{group}",)).fetchone()
        return dict(row) if row else None

    def put_tle_group(self, group: str, download: PublicDownload, now: datetime, attempt_id: str):
        if download.source_url != tle_group_url(group) or len(download.content) > MAX_TLE_GROUP_BYTES:
            raise ValueError("Unexpected legacy group source or size.")
        resource = f"gp:group:{group}"
        with self.database.connect() as connection:
            self._finish_claim(connection, resource, attempt_id, now)
            connection.execute("""
                INSERT INTO legacy_satellite_groups VALUES (?, ?)
                ON CONFLICT(resource) DO UPDATE SET content=excluded.content
                """, (resource, download.content))
            self._record_success(connection, resource, download, now)

    def satellite_owner_codes(self, identifiers: list[str]) -> dict[str, str]:
        # Ownership is optional enrichment from the shared local SATCAT snapshot,
        # never a reason to launch six additional remote group queries.
        if not identifiers:
            return {}
        if len(identifiers) > 240:
            raise ValueError("Too many legacy satellite ownership lookups.")
        placeholders = ",".join("?" for _ in identifiers)
        with self.database.connect() as connection:
            rows = connection.execute(
                f"SELECT catalog_id, owner_code FROM public_catalog WHERE catalog_id IN ({placeholders})",
                identifiers,
            ).fetchall()
        return {row[0]: row[1] for row in rows if row[1]}

    def get_csv_group(self, group: str) -> dict | None:
        csv_group_url(group)
        with self.database.connect() as connection:
            row = connection.execute("""
                SELECT g.content, d.ingested_at_utc, d.source_updated_at_utc, d.source_url
                FROM satellite_csv_groups g JOIN public_catalog_downloads d ON d.resource=g.resource
                WHERE g.resource=?
                """, (f"gp:csv-group:{group}",)).fetchone()
        return dict(row) if row else None

    def put_csv_group(self, group: str, download: PublicDownload, now: datetime, attempt_id: str):
        if download.source_url != csv_group_url(group) or len(download.content) > MAX_TLE_GROUP_BYTES:
            raise ValueError("Unexpected CSV group source or size.")
        resource = f"gp:csv-group:{group}"
        with self.database.connect() as connection:
            self._finish_claim(connection, resource, attempt_id, now)
            connection.execute("""INSERT INTO satellite_csv_groups VALUES (?, ?)
                ON CONFLICT(resource) DO UPDATE SET content=excluded.content""", (resource, download.content))
            self._record_success(connection, resource, download, now)

    def legacy_group_status(self) -> list[dict]:
        with self.database.connect() as connection:
            rows = connection.execute("""
                SELECT * FROM public_catalog_downloads
                WHERE resource LIKE 'gp:group:%' ORDER BY resource
                """).fetchall()
        return [dict(row) for row in rows]

    def get_record(self, identifier: str) -> CatalogRecord | None:
        with self.database.connect() as connection:
            row = connection.execute("SELECT record_json FROM public_catalog WHERE catalog_id=?", (identifier,)).fetchone()
        return CatalogRecord.model_validate_json(row[0]) if row else None

    def search(self, query="", object_type=None, activity=None, owner=None, center="EA", unavailable=False, limit=50, offset=0, include_decayed=False):
        clauses, params = [], []
        for column, value in (("object_type", object_type), ("activity", activity), ("owner_code", owner), ("orbit_center", center)):
            if value:
                clauses.append(f"{column}=?")
                params.append(value)
        for token in query.casefold().split()[:8]:
            # Treat user SQL wildcard characters literally, not as expensive patterns.
            token = token.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            clauses.append("search_text LIKE ? ESCAPE '\\'")
            params.append(f"%{token}%")
        if unavailable:
            clauses.append("data_status_code IN ('NEA', 'NIE', 'NCE')")
        if not include_decayed and activity != "decayed":
            clauses.append("activity != 'decayed'")
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        with self.database.connect() as connection:
            total = connection.execute("SELECT COUNT(*) FROM public_catalog" + where, params).fetchone()[0]
            rows = connection.execute(
                "SELECT record_json FROM public_catalog" + where + " ORDER BY name COLLATE NOCASE, catalog_id LIMIT ? OFFSET ?",
                [*params, min(100, max(1, limit)), max(0, offset)],
            ).fetchall()
        return {"total": total, "offset": offset, "records": [json.loads(row[0]) for row in rows]}

    def status(self) -> dict:
        with self.database.connect() as connection:
            total = connection.execute("SELECT COUNT(*) FROM public_catalog").fetchone()[0]
            elements = connection.execute("SELECT COUNT(*) FROM public_earth_elements WHERE elements_json IS NOT NULL").fetchone()[0]
        return {"catalog_count": total, "cached_element_count": elements,
                "catalog_download": self.download_status("satcat"), "refresh_guard": self.refresh_status(),
                "catalog_update_check": self.catalog_update_status()}
