"""Owner-only terminal commands. No public administration endpoint or remote startup sync."""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import time

from .config import get_settings
from .database import Database
from .usage import UsageCounters
from .backup_verification import inspect_backup


def backup_database(source: Path, destination: Path, public_copy: bool = False) -> dict:
    source = source.resolve(strict=True)
    destination = destination.resolve()
    if source == destination:
        raise ValueError("Backup destination must differ from the live database.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation protects an existing backup, including from concurrent commands.
    with destination.open("xb"):
        pass
    try:
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original:
            with closing(sqlite3.connect(destination)) as backup:
                original.backup(backup)
                if backup.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise ValueError("Backup failed SQLite integrity validation.")
                count = backup.execute("SELECT COUNT(*) FROM object_records").fetchone()[0]
                if not count:
                    raise ValueError("Object cache is empty. Prepare source data locally before public launch.")
                if public_copy:
                    backup.execute("DROP TABLE IF EXISTS usage_daily")
                    backup.commit()
                    backup.execute("VACUUM")
        return {"backup": str(destination), "objects": count, "integrity": "ok", "usage_totals_removed": public_copy}
    except Exception:
        destination.unlink()  # Only the new file exclusively created by this call.
        raise


def restore_database(source: Path, destination: Path) -> dict:
    """Restore to a NEW file; never switch the running service or overwrite data."""
    before = inspect_backup(source)
    backup_database(source, destination)
    try:
        restored = inspect_backup(destination)
        if before["science_sha256"] != restored["science_sha256"]:
            raise ValueError("Restored science records do not match the backup; source may have changed.")
    except Exception:
        destination.unlink()  # Only the new file backup_database created successfully.
        raise
    return {
        "restored": restored, "science_records_match": True, "service_configuration_changed": False,
        "next_action": "Point a stopped/test service at this new path, then check /ready, object data and shared links.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    backup = sub.add_parser("backup", help="Consistent SQLite backup; refuses to overwrite.")
    backup.add_argument("destination", type=Path)
    backup.add_argument("--public-copy", action="store_true", help="Exclude local usage totals from a pilot seed.")
    verify = sub.add_parser("verify-backup", help="Read-only integrity, counts, epochs and science-record fingerprint.")
    verify.add_argument("source", type=Path)
    restore = sub.add_parser("restore", help="Verified recovery into a NEW file; refuses overwrite and does not change the running service.")
    restore.add_argument("source", type=Path)
    restore.add_argument("destination", type=Path)
    sub.add_parser("usage-report", help="Prune and print optional daily counters; no visitor records exist.")
    refresh = sub.add_parser("refresh", help="Explicit network operation using existing upstream cooldowns.")
    refresh.add_argument("--catalog", action="store_true")
    refresh.add_argument("--orbit", action="append", default=[], help="One public catalog ID; repeat at most 20 times.")
    refresh.add_argument("--natural-objects", action="store_true", help="Refresh the existing Horizons snapshot.")
    sub.add_parser("catalog-refresh-status", help="Show the persistent CelesTrak download guard; no network request.")
    resume = sub.add_parser("resume-catalog-refresh", help="Clear a reviewed guard, not cooldowns; does not download.")
    resume.add_argument("--attempt-id", required=True, help="Exact attempt_id from catalog-refresh-status.")
    resume.add_argument("--acknowledge-source-review", action="store_true", required=True,
                        help="Confirm the source failure/usage policy has been investigated before resuming.")
    resume.add_argument("--confirm-no-active-refresh", action="store_true", required=True,
                        help="Confirm all refresh workers are stopped, including interrupted owner-mode requests.")
    sub.add_parser("jpl-refresh-status", help="Inspect persistent JPL guard/cache without any remote request.")
    jpl_resume = sub.add_parser("resume-jpl-refresh", help="Release a reviewed JPL stop without bypassing backoff or sending requests.")
    jpl_resume.add_argument("--attempt-id", required=True)
    jpl_resume.add_argument("--acknowledge-source-review", action="store_true", required=True)
    jpl_resume.add_argument("--confirm-no-active-refresh", action="store_true", required=True)
    serve = sub.add_parser("serve", help="Public-safe settings, single worker, no access logs or auto-downloads.")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=int(os.getenv("PORT", "8001")))
    args = parser.parse_args()
    if args.command in {"verify-backup", "restore"}:
        try:
            result = inspect_backup(args.source) if args.command == "verify-backup" else restore_database(args.source, args.destination)
        except (OSError, ValueError, sqlite3.Error) as error:
            parser.exit(1, f"{args.command} failed: {error}\n")
        print(json.dumps(result, indent=2))
        return
    if args.command == "serve":
        os.environ["SSV_PUBLIC_MODE"] = "1"
        get_settings.cache_clear()
        import uvicorn
        uvicorn.run("app.main:app", host=args.host, port=args.port, workers=1,
                    access_log=False, proxy_headers=False, server_header=False,
                    limit_concurrency=32, timeout_keep_alive=5, h11_max_incomplete_event_size=16384)
        return
    database = Database(get_settings().database_path)
    if args.command == "backup":
        print(json.dumps(backup_database(database.database_path, args.destination, args.public_copy), indent=2))
    elif args.command == "usage-report":
        usage = UsageCounters(database)
        usage.initialize()
        print(json.dumps(usage.report(), indent=2))
    elif args.command in {"catalog-refresh-status", "resume-catalog-refresh"}:
        from .services.public_catalog_repository import PublicCatalogRepository
        repository = PublicCatalogRepository(database)
        repository.initialize()
        try:
            guard = (repository.resume_refresh(args.attempt_id, datetime.now(timezone.utc))
                     if args.command == "resume-catalog-refresh" else repository.refresh_status())
        except ValueError as error:
            parser.exit(1, f"Recovery refused: {error}\n")
        print(json.dumps({"refresh_guard": guard, "download_attempted": False,
                          "catalog_update_check": repository.catalog_update_status(),
                          "legacy_groups": repository.legacy_group_status()}, indent=2))
    elif args.command in {"jpl-refresh-status", "resume-jpl-refresh"}:
        from .services.jpl_api_client import user_agent
        from .services.jpl_request_store import JplRequestError, JplRequestStore
        store = JplRequestStore(database)
        store.initialize()
        try:
            result = (store.resume(args.attempt_id, datetime.now(timezone.utc))
                      if args.command == "resume-jpl-refresh" else store.status())
        except ValueError as error:
            parser.exit(1, f"Recovery refused: {error}\n")
        try:
            user_agent(get_settings().jpl_contact)
            configured = True
        except JplRequestError:
            configured = False
        print(json.dumps({**result, "contact_configured": configured, "download_attempted": False}, indent=2))
    elif args.command == "refresh":
        if len(args.orbit) > 20:
            parser.error("Limit each refresh invocation to 20 explicitly chosen catalog IDs.")
        if not (args.catalog or args.orbit or args.natural_objects):
            parser.error("Choose --catalog, --orbit ID or --natural-objects. Nothing was downloaded.")
        from .repository import EphemerisRepository
        from .services.horizons_ephemeris import JplHorizonsEphemerisProvider
        from .services.sync_service import SyncService
        from .services.public_catalog_repository import PublicCatalogRepository
        from .services.public_catalog_provider import CelesTrakPublicProvider, catalog_id
        from .services.public_catalog_service import PublicCatalogService
        ids = [catalog_id(value) for value in args.orbit]
        database.initialize()
        repository = PublicCatalogRepository(database)
        repository.initialize()
        provider = CelesTrakPublicProvider()
        service = PublicCatalogService(repository, provider, provider)
        if args.natural_objects:
            from .services.jpl_api_client import JplApiClient
            from .services.jpl_request_store import JplRequestStore
            store = JplRequestStore(database)
            store.initialize()
            client = JplApiClient(store, get_settings().jpl_contact)
            result = SyncService(EphemerisRepository(database), JplHorizonsEphemerisProvider(client)).run_manual_sync()
            print(result.model_dump_json())
            if result.status != "success":
                raise SystemExit(1)
        if args.catalog:
            result = service.sync_catalog()
            print(json.dumps(result, default=str))
            if result["refresh_guard"]["state"] != "ready" or result["catalog_download"].get("error"):
                raise SystemExit(1)  # Never proceed to another object after the first failure.
        for index, identifier in enumerate(ids):
            if index:
                time.sleep(2.1)  # Respect the provider's cross-object pacing as well as per-ID cooldowns.
            result = service.sync_elements(identifier)
            print(json.dumps(result, default=str))
            if result["refresh_guard"]["state"] != "ready" or result["download"].get("error"):
                raise SystemExit(1)


if __name__ == "__main__":
    main()
