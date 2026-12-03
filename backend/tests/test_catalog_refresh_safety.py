"""Offline failure/recovery checks. No CelesTrak data or external network needed."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from email.message import Message
from io import BytesIO
import json
from threading import Barrier
from urllib.error import URLError
from urllib.request import HTTPSHandler, build_opener
from urllib.response import addinfourl

import pytest

from app import pilot_ops
from app.config import get_settings
from app.database import Database
from app.public_catalog_api import create_public_catalog_router
from app.services import public_catalog_provider as provider_module
from app.services.public_catalog_provider import CelesTrakPublicProvider, PublicSourceError
from app.services.public_catalog_repository import PublicCatalogRepository
from app.services.public_catalog_service import PublicCatalogService, CATALOG_INTERVAL
from test_public_catalog import EPOCH, FakePublicProvider, catalog_csv


@pytest.fixture
def cached(tmp_path):
    repo = PublicCatalogRepository(Database(tmp_path / "cache.sqlite3"))
    repo.initialize()
    source = FakePublicProvider()
    clock = [EPOCH]
    service = PublicCatalogService(repo, source, source, lambda: clock[0])
    service.sync_catalog()
    service.sync_elements("5")
    return repo, source, clock, service


class FixtureHTTPS(HTTPSHandler):
    """Use urllib's real status/redirect chain without opening a socket."""
    def __init__(self, status, content=b"fixture"):
        super().__init__()
        self.status = status
        self.content = content
        self.requests = []

    def https_open(self, request):
        self.requests.append(request.full_url)
        headers = Message()
        headers["Location"] = "https://example.invalid/should-never-be-followed?private=value"
        headers["Last-Modified"] = "Tue, 27 Jun 2000 18:50:19 GMT"
        response = addinfourl(BytesIO(self.content), headers, request.full_url,
                             self.status if len(self.requests) == 1 else 200)
        response.msg = "fixture only"
        return response


@pytest.mark.parametrize("status", [201, 202, 204, 206, 300, 301, 302, 303, 304, 307, 308, 403, 404, 429, 500, 503])
def test_strict_http_status_and_redirects_are_never_followed(monkeypatch, status):
    handler = FixtureHTTPS(status, b"untrusted response body")
    monkeypatch.setattr(provider_module, "build_opener", lambda *handlers: build_opener(*handlers, handler))
    with pytest.raises(PublicSourceError) as caught:
        CelesTrakPublicProvider().fetch_catalog()
    assert caught.value.http_status == status
    assert len(handler.requests) == 1
    assert "private" not in str(caught.value) and "untrusted" not in str(caught.value)


def test_http_200_preserves_source_and_modification_time(monkeypatch):
    handler = FixtureHTTPS(200, catalog_csv())
    monkeypatch.setattr(provider_module, "build_opener", lambda *handlers: build_opener(*handlers, handler))
    result = CelesTrakPublicProvider().fetch_catalog()
    assert result.content == catalog_csv()
    assert result.source_url == provider_module.SATCAT_URL
    assert result.source_updated_at_utc == EPOCH.replace(microsecond=0)
    assert len(handler.requests) == 1


@pytest.mark.parametrize("kind", ["http", "network", "invalid", "unexpected"])
def test_first_failure_stops_all_resources_across_restart(cached, monkeypatch, kind):
    repo, source, clock, service = cached
    before_elements = repo.get_elements("5")
    before_catalog = repo.search(center=None)
    clock[0] += timedelta(hours=13)
    failures = {
        "http": PublicSourceError(503),
        "network": URLError("private host details"),
        "invalid": ValueError("private response body"),
        "unexpected": RuntimeError("private internal path"),
    }
    def fail():
        source.catalog_calls += 1
        raise failures[kind]
    monkeypatch.setattr(source, "fetch_catalog", fail)
    stopped = service.sync_catalog()["refresh_guard"]
    assert stopped["state"] == "stopped"
    assert stopped["http_status"] == (503 if kind == "http" else None)
    assert "private" not in stopped["reason"]
    assert stopped["resource"] == "satcat" and stopped["attempt_id"]
    # Even expired resource cooldowns/new processes cannot resume a stopped source.
    clock[0] += timedelta(days=30)
    restarted_repo = PublicCatalogRepository(Database(repo.database.database_path))
    restarted_repo.initialize()
    restarted = PublicCatalogService(restarted_repo, source, source, lambda: clock[0])
    restarted.sync_catalog()
    restarted.sync_elements("5")
    restarted.sync_elements("100001")
    assert (source.catalog_calls, source.element_calls) == (2, 1)
    assert repo.refresh_status() == stopped
    assert repo.search(center=None) == before_catalog
    assert repo.get_elements("5") == before_elements
    assert restarted.inspect("5", EPOCH)["availability"] == "propagated"


def test_gp_failure_stops_catalog_and_other_objects(cached):
    repo, source, clock, service = cached
    clock[0] += timedelta(hours=13)
    source.fail = True
    service.sync_elements("5")
    clock[0] += timedelta(days=1)
    service.sync_elements("100001")
    service.sync_catalog()
    assert (source.catalog_calls, source.element_calls) == (1, 2)
    assert repo.refresh_status()["resource"] == "gp:5"


@pytest.mark.parametrize("target", ["catalog", "elements"])
def test_malformed_success_payload_stops_without_replacing_cache(cached, target):
    repo, source, clock, service = cached
    clock[0] += timedelta(hours=13)
    before = repo.get_elements("5")
    source.catalog = b"<html>unavailable</html>"
    source.elements = b"not OMM"
    result = service.sync_catalog() if target == "catalog" else service.sync_elements("5")
    assert result["refresh_guard"]["failure_code"] == "invalid_response"
    assert repo.status()["catalog_count"] == 6
    assert repo.get_elements("5") == before


def test_empty_gp_is_success_not_an_error_or_fabricated_position(cached):
    repo, source, clock, service = cached
    clock[0] += timedelta(hours=3)
    source.elements = b"[]"
    result = service.sync_elements("5")
    assert result["refresh_guard"]["state"] == "ready"
    assert repo.get_elements("5") is None
    assert service.inspect("5", clock[0])["position_km"] is None


def test_recovery_is_deliberate_preserves_cooldown_and_allows_later_success(cached):
    repo, source, clock, service = cached
    clock[0] += timedelta(hours=3)
    source.fail = True
    service.sync_elements("5")
    guard = repo.refresh_status()
    failed_status = repo.download_status("gp:5")
    with pytest.raises(ValueError, match="changed"):
        repo.resume_refresh("stale-attempt-id", clock[0])
    assert repo.refresh_status() == guard
    repo.resume_refresh(guard["attempt_id"], clock[0])
    assert repo.download_status("gp:5") == failed_status
    source.fail = False
    service.sync_elements("5")
    assert source.element_calls == 2  # Recovery did not bypass two-hour cooldown.
    clock[0] += timedelta(hours=2)
    service.sync_elements("5")
    assert source.element_calls == 3
    assert repo.refresh_status()["state"] == "ready"
    assert repo.download_status("gp:5")["error"] is None
    with pytest.raises(ValueError):
        repo.resume_refresh(guard["attempt_id"], clock[0])


def test_concurrent_claims_share_a_single_persistent_lease(cached):
    repo, _, clock, _ = cached
    clock[0] += timedelta(hours=13)
    barrier = Barrier(2)
    def claim(resource):
        separate = PublicCatalogRepository(Database(repo.database.database_path))
        barrier.wait(timeout=5)
        return separate.claim_download(resource, clock[0], CATALOG_INTERVAL)
    with ThreadPoolExecutor(max_workers=2) as pool:
        claims = list(pool.map(claim, ["satcat", "gp:100001"]))
    assert sum(value is not None for value in claims) == 1
    assert repo.refresh_status()["state"] == "in_progress"
    # An interrupted worker does not acquire a timed automatic retry.
    restarted = PublicCatalogRepository(Database(repo.database.database_path))
    restarted.initialize()
    assert restarted.claim_download("gp:5", clock[0] + timedelta(days=365), CATALOG_INTERVAL) is None


def test_recovery_fences_old_worker_response_and_new_stop(cached):
    repo, source, clock, _ = cached
    clock[0] += timedelta(hours=13)
    old = repo.claim_download("satcat", clock[0], CATALOG_INTERVAL)
    repo.resume_refresh(old, clock[0])
    newer = repo.claim_download("gp:100001", clock[0], CATALOG_INTERVAL)
    before = repo.search(center=None)
    with pytest.raises(ValueError, match="stale"):
        repo.replace_catalog([], source.fetch_catalog(), clock[0], old)
    repo.record_failure("satcat", old, clock[0], "old failure", "network", None)
    assert repo.refresh_status()["attempt_id"] == newer
    assert repo.search(center=None) == before
    with pytest.raises(ValueError):
        repo.resume_refresh(old, clock[0])


def test_catalog_transaction_rolls_back_before_recording_failure(cached, monkeypatch):
    repo, source, clock, service = cached
    clock[0] += timedelta(hours=13)
    original = repo.search(center=None)
    def fail(*args):
        raise RuntimeError("fixture transaction failed")
    monkeypatch.setattr(repo, "_record_success", fail)
    result = service.sync_catalog()
    assert result["refresh_guard"]["state"] == "stopped"
    assert repo.search(center=None) == original


def test_old_cache_failure_requires_review_without_replaying_remote_error(cached):
    repo, _, _, _ = cached
    with repo.database.connect() as connection:
        connection.execute("DROP TABLE public_catalog_refresh_guard")
        connection.execute("UPDATE public_catalog_downloads SET error='private old response' WHERE resource='satcat'")
    repo.initialize()
    guard = repo.refresh_status()
    assert guard["state"] == "stopped" and guard["failure_code"] == "previous_failure"
    assert "private" not in guard["reason"]
    repo.initialize()
    assert repo.refresh_status() == guard


def test_router_exposes_status_but_not_recovery_endpoint(cached):
    repo, source, clock, service = cached
    clock[0] += timedelta(hours=13)
    source.fail = True
    service.sync_catalog()
    router = create_public_catalog_router(service)
    status = next(route.endpoint for route in router.routes if route.path.endswith("/status"))
    assert status()["refresh_guard"]["state"] == "stopped"
    assert not any("resume" in route.path for route in router.routes)


def test_cross_object_pacing_is_atomic_and_does_not_pause_source(cached):
    repo, source, clock, service = cached
    result = service.sync_elements("100001")
    assert result["message"] == "Please wait two seconds between orbital-source requests."
    assert result["refresh_guard"]["state"] == "ready"
    assert source.element_calls == 1
    clock[0] += timedelta(seconds=2)
    source.elements = b"[]"
    service.sync_elements("100001")
    assert source.element_calls == 2
    assert repo.refresh_status()["state"] == "ready"


def test_interrupted_request_is_blocked_until_operator_recovery(cached, monkeypatch):
    repo, source, clock, service = cached
    clock[0] += timedelta(hours=13)
    def interrupt():
        raise KeyboardInterrupt()
    monkeypatch.setattr(source, "fetch_catalog", interrupt)
    with pytest.raises(KeyboardInterrupt):
        service.sync_catalog()
    guard = repo.refresh_status()
    assert guard["state"] == "in_progress"
    clock[0] += timedelta(days=1)
    assert service.sync_elements("100001")["refresh_guard"] == guard
    repo.resume_refresh(guard["attempt_id"], clock[0])
    source.elements = b"[]"
    assert service.sync_elements("100001")["refresh_guard"]["state"] == "ready"


def configure_cli(monkeypatch, repo, args):
    settings = replace(get_settings(), database_path=repo.database.database_path)
    monkeypatch.setattr(pilot_ops, "get_settings", lambda: settings)
    monkeypatch.setattr("sys.argv", ["pilot_ops", *args])


@pytest.mark.parametrize("catalog", [True, False])
def test_cli_exits_on_first_failure_without_starting_next_request(cached, monkeypatch, catalog):
    repo, source, _, _ = cached
    source.fail = True
    monkeypatch.setattr(provider_module, "CelesTrakPublicProvider", lambda: source)
    sleeps = []
    monkeypatch.setattr(pilot_ops.time, "sleep", sleeps.append)
    configure_cli(monkeypatch, repo, ["refresh", *(["--catalog"] if catalog else []),
                                    "--orbit", "5", "--orbit", "100001"])
    with pytest.raises(SystemExit) as caught:
        pilot_ops.main()
    assert caught.value.code == 1
    assert (source.catalog_calls, source.element_calls) == ((2, 1) if catalog else (1, 2))
    assert sleeps == []


def test_cli_status_and_acknowledged_recovery_do_not_download(cached, monkeypatch, capsys):
    repo, source, clock, service = cached
    source.fail = True
    clock[0] += timedelta(hours=13)
    service.sync_catalog()
    attempt = repo.refresh_status()["attempt_id"]
    configure_cli(monkeypatch, repo, ["catalog-refresh-status"])
    pilot_ops.main()
    assert json.loads(capsys.readouterr().out)["refresh_guard"]["attempt_id"] == attempt
    configure_cli(monkeypatch, repo, ["resume-catalog-refresh", "--attempt-id", attempt])
    with pytest.raises(SystemExit) as caught:
        pilot_ops.main()
    assert caught.value.code == 2
    assert repo.refresh_status()["state"] == "stopped"
    configure_cli(monkeypatch, repo, ["resume-catalog-refresh", "--attempt-id", attempt,
                                    "--acknowledge-source-review", "--confirm-no-active-refresh"])
    pilot_ops.main()
    result = json.loads(capsys.readouterr().out)
    assert result["refresh_guard"]["state"] == "ready"
    assert result["download_attempted"] is False
    assert (source.catalog_calls, source.element_calls) == (2, 1)
