"""Read-only structural checks and logical fingerprints of server science caches."""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3

SCIENCE_TABLES = {
    "source_records": "source_id",
    "object_records": "object_id",
    "state_vectors": "object_id",
    "sync_runs": "sync_run_id",
    "public_catalog": "catalog_id",
    "public_catalog_downloads": "resource",
    "public_earth_elements": "catalog_id",
    "public_catalog_refresh_guard": "provider_id",
    "public_catalog_update_check": "resource",
    "legacy_satellite_groups": "resource",
    "satellite_csv_groups": "resource",
    "jpl_request_guard": "provider_id",
    "jpl_response_cache": "cache_key",
}
REQUIRED_TABLES = {"source_records", "object_records", "state_vectors", "sync_runs"}


def inspect_backup(path: Path) -> dict:
    """Never create, initialize, migrate, or refresh the inspected database."""
    path = path.resolve(strict=True)
    counts = {}
    digest = hashlib.sha256()
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as connection:
        connection.execute("PRAGMA query_only=ON")
        connection.execute("BEGIN")  # All counts and hashes describe the same snapshot.
        if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity check failed.")
        if connection.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("Cache contains broken foreign-key relationships.")
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not REQUIRED_TABLES <= tables:
            raise ValueError("Backup is missing required SSV science tables.")
        for table, key in SCIENCE_TABLES.items():
            if table not in tables:
                continue
            cursor = connection.execute(f'SELECT * FROM "{table}" ORDER BY "{key}"')
            digest.update(json.dumps([table, [column[0] for column in cursor.description]]).encode())
            count = 0
            for row in cursor:
                # Response-cache BLOBs retain exact upstream bytes across restores.
                values = [{"bytes_hex": value.hex()} if isinstance(value, bytes) else value for value in row]
                digest.update(json.dumps(values, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8"))
                digest.update(b"\n")
                count += 1
            counts[table] = count
        if not counts["object_records"]:
            raise ValueError("Backup has no cached objects.")
        incomplete = connection.execute("""
            SELECT o.object_id FROM object_records o
            LEFT JOIN source_records s ON s.source_id=o.source_id
            LEFT JOIN state_vectors v ON v.object_id=o.object_id
            WHERE s.source_id IS NULL OR v.object_id IS NULL
               OR v.epoch_utc IS NULL OR v.epoch_utc=''
               OR v.reference_frame IS NULL OR v.reference_frame=''
               OR v.origin_body IS NULL OR v.origin_body=''
               OR v.position_x_km IS NULL OR v.position_y_km IS NULL OR v.position_z_km IS NULL
            LIMIT 1
        """).fetchone()
        if incomplete:
            raise ValueError("A cached object is missing its source, vector or frame/epoch metadata.")
        epochs = connection.execute("SELECT MIN(epoch_utc), MAX(epoch_utc) FROM state_vectors").fetchone()
        downloads = []
        if "public_catalog_downloads" in tables:
            downloads = [
                {"resource": row[0], "source_updated_at_utc": row[1], "ingested_at_utc": row[2]}
                for row in connection.execute("""
                    SELECT resource, source_updated_at_utc, ingested_at_utc
                    FROM public_catalog_downloads ORDER BY resource
                """)
            ]
        usage_rows = connection.execute("SELECT COUNT(*) FROM usage_daily").fetchone()[0] if "usage_daily" in tables else 0
    return {
        "path": str(path), "integrity": "ok", "science_sha256": digest.hexdigest(),
        "table_counts": counts, "cached_epoch_min_utc": epochs[0], "cached_epoch_max_utc": epochs[1],
        "catalog_sources": downloads, "usage_rows": usage_rows,
        "private_browser_places_included": False,
        "limits": "Structural integrity and exact logical records, not scientific accuracy or data freshness. Browser pins/bookmarks need their separate JSON export.",
    }
