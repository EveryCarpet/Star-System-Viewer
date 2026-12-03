"""Synthetic directory/CSV revisions only: these tests never contact CelesTrak."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
import json
from threading import Barrier
from urllib.request import build_opener

import pytest

from app import pilot_ops
from app.database import Database
from app.public_catalog_api import create_public_catalog_router
from app.services import public_catalog_provider as provider_module
from app.services.public_catalog_provider import (
    CatalogRevision, CelesTrakPublicProvider, MAX_CATALOG_BYTES, MAX_DIRECTORY_BYTES,
    PublicSourceError, SATCAT_DIRECTORY_URL, parse_catalog_revision,
)
from app.services.public_catalog_repository import PublicCatalogRepository
from app.services.public_catalog_service import CATALOG_INTERVAL, PublicCatalogService
from test_catalog_refresh_safety import FixtureHTTPS, configure_cli
from test_public_catalog import EPOCH, FakePublicProvider, catalog_csv


DIRECTORY_ROW = {
    "FILE_NAME": "satcat.csv", "FILE_SIZE": 600,
    "FILE_MTIME": "2000-06-27 18:50:19 UTC",
}


class StableProvider(FakePublicProvider):
    def __init__(self):
        super().__init__()
        self.catalog_revision = EPOCH.replace(microsecond=0)
        self.events = []

    def fetch_catalog_revision(self):
        self.events.append("directory")
        self.directory_calls += 1
        return CatalogRevision(self.catalog_revision, len(self.catalog))

    def fetch_catalog(self):
        self.events.append("csv")
        return super().fetch_catalog()


@pytest.fixture
def fixture(tmp_path):
    repo = PublicCatalogRepository(Database(tmp_path / "catalog.sqlite3"))
    repo.initialize()
    source = StableProvider()
    clock = [EPOCH]
    service = PublicCatalogService(repo, source, source, lambda: clock[0])
    return repo, source, clock, service


def test_directory_shape_and_explicit_utc():
    rows = [{"FILE_NAME": "other.csv"}, DIRECTORY_ROW]
    revision = parse_catalog_revision(json.dumps(rows).encode())
    assert revision == CatalogRevision(EPOCH.replace(microsecond=0), 600)


@pytest.mark.parametrize("payload", [
    {}, [], [None], [DIRECTORY_ROW] * 2, [DIRECTORY_ROW] * 129,
    [{**DIRECTORY_ROW, "FILE_NAME": "../satcat.csv"}],
    [{**DIRECTORY_ROW, "FILE_NAME": "https://example.invalid/satcat.csv"}],
    [{**DIRECTORY_ROW, "FILE_SIZE": True}],
    [{**DIRECTORY_ROW, "FILE_SIZE": 600.0}],
    [{**DIRECTORY_ROW, "FILE_SIZE": "600"}],
    [{**DIRECTORY_ROW, "FILE_SIZE": 0}],
    [{**DIRECTORY_ROW, "FILE_SIZE": -1}],
    [{**DIRECTORY_ROW, "FILE_SIZE": MAX_CATALOG_BYTES + 1}],
    [{**DIRECTORY_ROW, "FILE_SIZE": float("nan")}],
    [{**DIRECTORY_ROW, "FILE_MTIME": "2000-02-30 18:50:19 UTC"}],
    [{**DIRECTORY_ROW, "FILE_MTIME": "2000-06-27 18:50:19"}],
    [{**DIRECTORY_ROW, "FILE_MTIME": "2000-06-27T18:50:19+00:00"}],
    [{"FILE_NAME": "satcat.csv"}],
])
def test_invalid_directory_is_rejected(payload):
    with pytest.raises(ValueError):
        parse_catalog_revision(json.dumps(payload).encode())


def test_duplicate_fields_and_unbounded_directory_rejected():
    with pytest.raises(ValueError, match="Duplicate"):
        parse_catalog_revision(b'[{"FILE_NAME":"satcat.csv","FILE_NAME":"other.csv"}]')
    with pytest.raises(ValueError, match="limit"):
        parse_catalog_revision(b" " * (MAX_DIRECTORY_BYTES + 1))


@pytest.mark.parametrize("status", [301, 304, 429, 503])
def test_directory_non_200_stops_without_redirect_or_retry(monkeypatch, status):
    handler = FixtureHTTPS(status, b"private remote details")
    monkeypatch.setattr(provider_module, "build_opener", lambda *handlers: build_opener(*handlers, handler))
    with pytest.raises(PublicSourceError) as caught:
        CelesTrakPublicProvider().fetch_catalog_revision()
    assert caught.value.http_status == status
    assert handler.requests == [SATCAT_DIRECTORY_URL]
    assert "private" not in str(caught.value)


def test_directory_transport_has_its_own_small_limit(monkeypatch):
    handler = FixtureHTTPS(200, b" " * (MAX_DIRECTORY_BYTES + 1))
    monkeypatch.setattr(provider_module, "build_opener", lambda *handlers: build_opener(*handlers, handler))
    with pytest.raises(ValueError, match="limit"):
        CelesTrakPublicProvider().fetch_catalog_revision()
    assert handler.requests == [SATCAT_DIRECTORY_URL]


def test_directory_200_uses_fixed_endpoint(monkeypatch):
    handler = FixtureHTTPS(200, json.dumps([DIRECTORY_ROW]).encode())
    monkeypatch.setattr(provider_module, "build_opener", lambda *handlers: build_opener(*handlers, handler))
    assert CelesTrakPublicProvider().fetch_catalog_revision().size_bytes == 600
    assert handler.requests == [SATCAT_DIRECTORY_URL]


def test_first_revision_then_unchanged_after_restart_preserves_data_and_ingestion(fixture):
    repo, source, clock, service = fixture
    assert service.sync_catalog()["catalog_update_check"]["outcome"] == "updated"
    service.sync_elements("5")
    before_catalog = repo.search(center=None)
    before_elements = repo.get_elements("5")
    before_download = repo.download_status("satcat")
    clock[0] += CATALOG_INTERVAL
    restarted = PublicCatalogRepository(Database(repo.database.database_path))
    restarted.initialize()
    service = PublicCatalogService(restarted, source, source, lambda: clock[0])
    result = service.sync_catalog()
    assert source.events == ["directory", "csv", "directory"]
    assert result["catalog_update_check"]["outcome"] == "unchanged"
    assert result["catalog_update_check"]["checked_at_utc"] == clock[0].isoformat()
    assert repo.search(center=None) == before_catalog
    assert repo.get_elements("5") == before_elements
    for field in ("ingested_at_utc", "source_updated_at_utc", "source_url"):
        assert result["catalog_download"][field] == before_download[field]
    assert result["refresh_guard"]["state"] == "ready"


def test_persistent_cooldown_boundary_and_backwards_clock(fixture):
    repo, source, clock, service = fixture
    service.sync_catalog()
    for elapsed in (-3600, 0, 43199):
        clock[0] = EPOCH + timedelta(seconds=elapsed)
        PublicCatalogService(repo, source, source, lambda: clock[0]).sync_catalog()
    assert source.directory_calls == 1
    clock[0] = EPOCH + CATALOG_INTERVAL
    service.sync_catalog()
    service.sync_catalog()
    assert (source.directory_calls, source.catalog_calls) == (2, 1)


def test_newer_revision_downloads_once_and_replaces_atomically(fixture):
    repo, source, clock, service = fixture
    service.sync_catalog()
    clock[0] += CATALOG_INTERVAL
    source.catalog_revision += timedelta(hours=1)
    source.catalog = catalog_csv({"OBJECT_NAME": "REVISED FIXTURE"})
    result = service.sync_catalog()
    service.sync_catalog()
    assert source.events == ["directory", "csv", "directory", "csv"]
    assert repo.get_record("5").name == "REVISED FIXTURE"
    assert result["catalog_update_check"]["outcome"] == "updated"
    assert result["catalog_download"]["ingested_at_utc"] == clock[0].isoformat()


def test_older_advertisement_never_rolls_back_cache(fixture):
    repo, source, clock, service = fixture
    service.sync_catalog()
    before = repo.search(center=None)
    source.catalog_revision -= timedelta(days=1)
    clock[0] += CATALOG_INTERVAL
    result = service.sync_catalog()
    assert result["catalog_update_check"]["outcome"] == "upstream_older"
    assert (source.directory_calls, source.catalog_calls) == (2, 1)
    assert repo.search(center=None) == before


@pytest.mark.parametrize("legacy", ["known", "unknown_epoch", "empty"])
def test_legacy_cache_requires_source_revision_and_rows_to_skip(fixture, legacy):
    repo, source, clock, service = fixture
    service.sync_catalog()
    with repo.database.connect() as connection:
        connection.execute("DROP TABLE public_catalog_update_check")
        if legacy == "unknown_epoch":
            connection.execute("UPDATE public_catalog_downloads SET source_updated_at_utc=NULL WHERE resource='satcat'")
        if legacy == "empty":
            connection.execute("DELETE FROM public_catalog")
    repo.initialize()
    clock[0] += CATALOG_INTERVAL
    result = service.sync_catalog()
    assert source.catalog_calls == (1 if legacy == "known" else 2)
    assert result["catalog_count"] == 6
    assert result["catalog_update_check"]["outcome"] == ("unchanged" if legacy == "known" else "updated")


@pytest.mark.parametrize("mismatch", ["size", "timestamp", "missing_timestamp", "source_url", "invalid_csv"])
def test_changed_file_must_match_directory_or_old_cache_survives(fixture, monkeypatch, mismatch):
    repo, source, clock, service = fixture
    service.sync_catalog()
    before = repo.search(center=None)
    previous_check = repo.catalog_update_status()
    clock[0] += CATALOG_INTERVAL
    source.catalog_revision += timedelta(hours=1)
    if mismatch == "invalid_csv":
        source.catalog = b"not a CSV"
    original = source.fetch_catalog
    def inconsistent():
        download = original()
        if mismatch == "size":
            return replace(download, content=download.content + b"\n")
        if mismatch == "timestamp":
            return replace(download, source_updated_at_utc=source.catalog_revision + timedelta(seconds=1))
        if mismatch == "missing_timestamp":
            return replace(download, source_updated_at_utc=None)
        if mismatch == "source_url":
            return replace(download, source_url="https://example.invalid/other")
        return download
    monkeypatch.setattr(source, "fetch_catalog", inconsistent)
    result = service.sync_catalog()
    assert result["refresh_guard"]["failure_code"] == "invalid_response"
    assert repo.search(center=None) == before
    assert repo.catalog_update_status() == previous_check
    clock[0] += timedelta(days=2)
    service.sync_catalog()
    assert (source.directory_calls, source.catalog_calls) == (2, 2)


@pytest.mark.parametrize("error", [PublicSourceError(429), OSError("private details"), ValueError("bad directory")])
def test_directory_failure_stops_csv_and_gp_across_restart(fixture, monkeypatch, error):
    repo, source, clock, service = fixture
    service.sync_catalog()
    clock[0] += CATALOG_INTERVAL
    def fail():
        source.directory_calls += 1
        raise error
    monkeypatch.setattr(source, "fetch_catalog_revision", fail)
    result = service.sync_catalog()
    assert result["refresh_guard"]["state"] == "stopped"
    assert "private" not in result["refresh_guard"]["reason"]
    clock[0] += timedelta(days=3)
    restarted = PublicCatalogRepository(Database(repo.database.database_path))
    restarted.initialize()
    replacement = PublicCatalogService(restarted, source, source, lambda: clock[0])
    replacement.sync_catalog()
    replacement.sync_elements("5")
    assert (source.directory_calls, source.catalog_calls, source.element_calls) == (2, 1, 0)
    assert restarted.refresh_status() == result["refresh_guard"]


def test_concurrent_services_share_one_directory_and_csv_attempt(fixture):
    repo, source, clock, _ = fixture
    barrier = Barrier(2)
    def sync(_):
        separate = PublicCatalogRepository(Database(repo.database.database_path))
        service = PublicCatalogService(separate, source, source, lambda: clock[0])
        barrier.wait(timeout=5)
        return service.sync_catalog()
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(sync, range(2)))
    assert source.events == ["directory", "csv"]
    assert repo.status()["catalog_count"] == 6
    assert repo.refresh_status()["state"] == "ready"


def test_directory_and_csv_share_lease_with_gp(fixture, monkeypatch):
    repo, source, clock, service = fixture
    service.sync_catalog()
    clock[0] += CATALOG_INTERVAL
    source.catalog_revision += timedelta(hours=1)
    other = PublicCatalogService(repo, source, source, lambda: clock[0])
    original = source.fetch_catalog_revision
    def check_lease():
        assert other.sync_elements("5")["refresh_guard"]["state"] == "in_progress"
        assert source.element_calls == 0
        return original()
    monkeypatch.setattr(source, "fetch_catalog_revision", check_lease)
    service.sync_catalog()
    assert source.catalog_calls == 2 and source.element_calls == 0


def test_superseded_directory_worker_cannot_start_csv(fixture, monkeypatch):
    repo, source, clock, service = fixture
    service.sync_catalog()
    clock[0] += CATALOG_INTERVAL
    source.catalog_revision += timedelta(hours=1)
    original = source.fetch_catalog_revision
    newer = []
    def replace_claim():
        revision = original()
        old = repo.refresh_status()["attempt_id"]
        repo.resume_refresh(old, clock[0])
        newer.append(repo.claim_download("gp:5", clock[0], timedelta(hours=2)))
        return revision
    monkeypatch.setattr(source, "fetch_catalog_revision", replace_claim)
    service.sync_catalog()
    assert source.catalog_calls == 1
    assert repo.refresh_status()["attempt_id"] == newer[0]


def test_interrupted_directory_and_manual_recovery_keep_cooldown(fixture, monkeypatch):
    repo, source, clock, service = fixture
    original = source.fetch_catalog_revision
    def interrupt():
        source.directory_calls += 1
        raise KeyboardInterrupt()
    monkeypatch.setattr(source, "fetch_catalog_revision", interrupt)
    with pytest.raises(KeyboardInterrupt):
        service.sync_catalog()
    guard = repo.refresh_status()
    assert guard["state"] == "in_progress"
    repo.resume_refresh(guard["attempt_id"], clock[0])
    monkeypatch.setattr(source, "fetch_catalog_revision", original)
    service.sync_catalog()
    assert (source.directory_calls, source.catalog_calls) == (1, 0)
    clock[0] += CATALOG_INTERVAL
    assert service.sync_catalog()["catalog_count"] == 6
    assert (source.directory_calls, source.catalog_calls) == (2, 1)


def test_status_route_and_cli_expose_last_check_without_downloading(fixture, monkeypatch, capsys):
    repo, source, _, service = fixture
    service.sync_catalog()
    router = create_public_catalog_router(service)
    status = next(route.endpoint for route in router.routes if route.path.endswith("/status"))
    assert status()["catalog_update_check"] == repo.catalog_update_status()
    configure_cli(monkeypatch, repo, ["catalog-refresh-status"])
    pilot_ops.main()
    output = json.loads(capsys.readouterr().out)
    assert output["catalog_update_check"] == repo.catalog_update_status()
    assert output["download_attempted"] is False
    assert (source.directory_calls, source.catalog_calls) == (1, 1)


def test_failed_unchanged_check_rolls_back_lease_completion(fixture, monkeypatch):
    repo, source, clock, service = fixture
    service.sync_catalog()
    before = repo.catalog_update_status()
    clock[0] += CATALOG_INTERVAL
    def fail(*args):
        raise RuntimeError("fixture write failed")
    monkeypatch.setattr(repo, "_record_catalog_check", fail)
    result = service.sync_catalog()
    assert result["refresh_guard"]["state"] == "stopped"
    assert result["refresh_guard"]["failure_code"] == "ingestion"
    assert repo.catalog_update_status() == before
    assert source.catalog_calls == 1
