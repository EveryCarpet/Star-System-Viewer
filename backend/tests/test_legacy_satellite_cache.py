"""Offline request-safety and compatibility tests; no live orbital downloads."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
import json
from threading import Event
from urllib.request import build_opener

import pytest
from sgp4.api import Satrec
from sgp4.io import fix_checksum

from app import pilot_ops
from app.database import Database
from app.services import public_catalog_provider as provider_module
from app.services.legacy_satellite_cache import LegacySatelliteCache, TLE_CACHE_TTL, parse_tle_sets
from app.services.public_catalog_provider import (
    CelesTrakPublicProvider, LEGACY_SATELLITE_GROUPS, MAX_TLE_GROUP_BYTES,
    PublicDownload, PublicSourceError, tle_group_url,
)
from app.services.public_catalog_repository import PublicCatalogRepository
from app.services.public_catalog_service import PublicCatalogService
from app.services.satellite_layer import SatelliteLayerService
from test_catalog_refresh_safety import FixtureHTTPS, configure_cli
from test_public_catalog import EPOCH, FakePublicProvider

# Existing python-sgp4 / Vallado arithmetic verification case, not live telemetry.
LINE1 = "1 00005U 58002B   00179.78495062  .00000023  00000-0  28098-4 0  4753"
LINE2 = "2 00005  34.2682 348.7242 1859667 331.7664  19.3264 10.82419157413667"
TLE = f"VANGUARD 1\n{LINE1}\n{LINE2}\n".encode()


class GroupProvider(FakePublicProvider):
    def __init__(self):
        super().__init__()
        self.group_calls = []
        self.payloads = {group: TLE for group in LEGACY_SATELLITE_GROUPS}
        self.failure = None

    def fetch_tle_group(self, group):
        self.group_calls.append(group)
        if self.failure:
            raise self.failure
        return PublicDownload(self.payloads[group], tle_group_url(group), EPOCH)


class Clock:
    def __init__(self):
        self.value = EPOCH
        self.sleeps = []

    def now(self):
        return self.value

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.value += timedelta(seconds=seconds)


@pytest.fixture
def setup(tmp_path):
    repo = PublicCatalogRepository(Database(tmp_path / "legacy.sqlite3"))
    repo.initialize()
    provider, clock = GroupProvider(), Clock()
    cache = LegacySatelliteCache(repo, provider, clock.now, clock.sleep)
    return repo, provider, clock, cache, SatelliteLayerService(cache)


def test_valid_named_tle_and_checksum_validation():
    assert parse_tle_sets(TLE.decode()) == [("VANGUARD 1", LINE1, LINE2)]


@pytest.mark.parametrize("content", [
    "", "No GP data found", "<html>error</html>", "\ufffd",
    f"name\n{LINE1}\n", TLE.decode() + TLE.decode(),
    f"name\n{LINE1[:-1]}0\n{LINE2}\n",
    f"name\n{LINE1}\n{LINE2[:-1]}\n",
    f"name\n{LINE1}\n{LINE2[:2]}00007{LINE2[7:]}\n",
    f"name\n{LINE1}\n{LINE2}\ntrailing junk",
    f"{'x' * 257}\n{LINE1}\n{LINE2}\n",
    f"name\tcontrol\n{LINE1}\n{LINE2}\n",
])
def test_malformed_group_is_not_partially_accepted(content):
    with pytest.raises(ValueError):
        parse_tle_sets(content)


def test_invalid_numeric_field_rejected_even_with_valid_checksum():
    broken = fix_checksum(LINE2[:52] + "not a value" + LINE2[63:])
    with pytest.raises(ValueError):
        parse_tle_sets(f"name\n{LINE1}\n{broken}")


@pytest.mark.parametrize("status", [201, 204, 301, 302, 304, 403, 404, 429, 500, 503])
def test_group_adapter_strict_status_no_redirect_no_retry(monkeypatch, status):
    handler = FixtureHTTPS(status, b"private response")
    monkeypatch.setattr(provider_module, "build_opener", lambda *handlers: build_opener(*handlers, handler))
    with pytest.raises(PublicSourceError) as caught:
        CelesTrakPublicProvider().fetch_tle_group("stations")
    assert caught.value.http_status == status
    assert handler.requests == [tle_group_url("stations")]
    assert "private" not in str(caught.value)


def test_group_adapter_200_and_small_response_limit(monkeypatch):
    handler = FixtureHTTPS(200, TLE)
    monkeypatch.setattr(provider_module, "build_opener", lambda *handlers: build_opener(*handlers, handler))
    assert CelesTrakPublicProvider().fetch_tle_group("stations").content == TLE
    handler.content = b"x" * (MAX_TLE_GROUP_BYTES + 1)
    with pytest.raises(ValueError, match="limit"):
        CelesTrakPublicProvider().fetch_tle_group("stations")


@pytest.mark.parametrize("group", ["active", "../stations", "stations&FORMAT=JSON", "", "https://example.invalid"])
def test_allowlist_rejects_arbitrary_queries_before_transport(monkeypatch, group):
    monkeypatch.setattr(provider_module, "build_opener", lambda *args: pytest.fail("Transport must not run"))
    with pytest.raises(ValueError):
        CelesTrakPublicProvider().fetch_tle_group(group)


def test_six_groups_cached_individually_survive_restart_and_reordered_requests(setup):
    repo, source, clock, _, service = setup
    result = service._fetch_tles(LEGACY_SATELLITE_GROUPS, 144)
    assert [tle.catalog_id for tle in result] == ["00005"]
    assert source.group_calls == list(LEGACY_SATELLITE_GROUPS)
    assert clock.sleeps == [2] * 5
    restarted_repo = PublicCatalogRepository(Database(repo.database.database_path))
    restarted_repo.initialize()
    restarted = SatelliteLayerService(LegacySatelliteCache(restarted_repo, source, clock.now, clock.sleep))
    restarted._fetch_tles(tuple(reversed(LEGACY_SATELLITE_GROUPS)), 1)
    restarted._fetch_tles(("stations",), 240)
    assert len(source.group_calls) == 6
    assert len(repo.legacy_group_status()) == 6


def test_fresh_cache_works_with_stopped_guard_but_expired_cache_is_not_presented_as_current(setup):
    repo, source, clock, cache, _ = setup
    cache.get_group("stations")
    attempt = repo.claim_download("satcat", clock.now(), timedelta(hours=12))
    repo.record_failure("satcat", attempt, clock.now(), "fixture stop", "network", None)
    source.failure = OSError("offline")
    restarted = LegacySatelliteCache(repo, source, clock.now, clock.sleep)
    assert restarted.get_group("stations")[0][0] == "VANGUARD 1"
    clock.value += TLE_CACHE_TTL
    with pytest.raises(RuntimeError, match="no fresh"):
        restarted.get_group("stations")
    assert source.group_calls == ["stations"]
    assert repo.get_tle_group("stations")["content"] == TLE


def test_two_hour_boundary_and_clock_rollback(setup):
    repo, source, clock, cache, _ = setup
    cache.get_group("stations")
    clock.value -= timedelta(seconds=1)
    with pytest.raises(RuntimeError, match="cooling down"):
        cache.get_group("stations")
    clock.value = EPOCH + TLE_CACHE_TTL - timedelta(microseconds=1)
    cache.get_group("stations")
    assert source.group_calls == ["stations"]
    clock.value = EPOCH + TLE_CACHE_TTL
    cache.get_group("stations")
    assert source.group_calls == ["stations", "stations"]
    assert repo.download_status("gp:group:stations")["ingested_at_utc"] == clock.now().isoformat()


@pytest.mark.parametrize("failure", [OSError("secret host"), PublicSourceError(429), ValueError("secret bytes")])
def test_first_group_failure_stops_batch_and_catalog_and_omm_after_restart(setup, failure):
    repo, source, clock, cache, service = setup
    public = PublicCatalogService(repo, source, source, clock.now)
    public.sync_catalog()
    source.failure = failure
    with pytest.raises(RuntimeError) as caught:
        service.fetch_satellites()
    assert "secret" not in str(caught.value)
    assert source.group_calls == ["stations"]
    guard = repo.refresh_status()
    assert guard["state"] == "stopped"
    clock.value += timedelta(days=1)
    restarted = PublicCatalogRepository(Database(repo.database.database_path))
    restarted.initialize()
    other = PublicCatalogService(restarted, source, source, clock.now)
    other.sync_catalog()
    other.sync_elements("5")
    with pytest.raises(RuntimeError):
        LegacySatelliteCache(restarted, source, clock.now, clock.sleep).get_group("visual")
    assert source.catalog_calls == 1 and source.element_calls == 0
    assert source.group_calls == ["stations"]
    assert restarted.refresh_status() == guard


@pytest.mark.parametrize("failure_path", ["catalog", "omm"])
def test_catalog_or_omm_failure_blocks_group_requests(setup, failure_path):
    repo, source, clock, cache, _ = setup
    public = PublicCatalogService(repo, source, source, clock.now)
    public.sync_catalog()
    clock.value += timedelta(hours=13)
    source.fail = True
    public.sync_catalog() if failure_path == "catalog" else public.sync_elements("5")
    with pytest.raises(RuntimeError, match="stopped"):
        cache.get_group("stations")
    assert source.group_calls == []


@pytest.mark.parametrize("damage", ["html", "size", "url", "checksum"])
def test_invalid_download_preserves_prior_blob_and_stops(setup, monkeypatch, damage):
    repo, source, clock, cache, _ = setup
    cache.get_group("stations")
    original = source.fetch_tle_group
    previous = repo.get_tle_group("stations")
    clock.value += TLE_CACHE_TTL
    def damaged(group):
        result = original(group)
        if damage == "html":
            return replace(result, content=b"<html>failure</html>")
        if damage == "size":
            return replace(result, content=b"x" * (MAX_TLE_GROUP_BYTES + 1))
        if damage == "url":
            return replace(result, source_url="https://example.invalid")
        return replace(result, content=TLE.replace(b"4753", b"4750"))
    monkeypatch.setattr(source, "fetch_tle_group", damaged)
    with pytest.raises(RuntimeError, match="validation"):
        cache.get_group("stations")
    assert repo.refresh_status()["state"] == "stopped"
    assert repo.get_tle_group("stations") == previous
    assert len(source.group_calls) == 2


def test_interruption_and_recovery_do_not_reset_cooldown(setup):
    repo, source, clock, cache, _ = setup
    source.failure = KeyboardInterrupt()
    with pytest.raises(KeyboardInterrupt):
        cache.get_group("stations")
    guard = repo.refresh_status()
    assert guard["state"] == "in_progress"
    restarted = LegacySatelliteCache(repo, source, clock.now, clock.sleep)
    with pytest.raises(RuntimeError):
        restarted.get_group("visual")
    repo.resume_refresh(guard["attempt_id"], clock.now())
    source.failure = None
    with pytest.raises(RuntimeError):
        restarted.get_group("stations")
    assert source.group_calls == ["stations"]
    clock.value = EPOCH + TLE_CACHE_TTL
    restarted.get_group("stations")
    assert source.group_calls == ["stations", "stations"]


def test_separate_workers_and_omm_share_single_lease(setup, monkeypatch):
    repo, source, clock, cache, _ = setup
    public = PublicCatalogService(repo, source, source, clock.now)
    public.sync_catalog()
    entered, finish = Event(), Event()
    original = source.fetch_tle_group
    def held(group):
        entered.set()
        assert finish.wait(timeout=5)
        return original(group)
    monkeypatch.setattr(source, "fetch_tle_group", held)
    other_repo = PublicCatalogRepository(Database(repo.database.database_path))
    other = LegacySatelliteCache(other_repo, source, clock.now, clock.sleep)
    with ThreadPoolExecutor(max_workers=1) as pool:
        worker = pool.submit(cache.get_group, "stations")
        try:
            assert entered.wait(timeout=5)
            with pytest.raises(RuntimeError):
                other.get_group("stations")
            public.sync_elements("5")
            assert source.element_calls == 0
        finally:
            finish.set()
        worker.result(timeout=5)
    other.get_group("stations")
    assert source.group_calls == ["stations"]


def test_transaction_failure_retains_original_and_stops(setup, monkeypatch):
    repo, source, clock, cache, _ = setup
    cache.get_group("stations")
    previous = repo.get_tle_group("stations")
    clock.value += TLE_CACHE_TTL
    source.payloads["stations"] = TLE.replace(b"VANGUARD 1", b"REVISED NAME")
    def fail(*args):
        raise RuntimeError("private database path")
    monkeypatch.setattr(repo, "_record_success", fail)
    with pytest.raises(RuntimeError) as caught:
        cache.get_group("stations")
    assert "private" not in str(caught.value)
    assert repo.get_tle_group("stations") == previous
    assert repo.refresh_status()["state"] == "stopped"


def test_late_worker_cannot_replace_cache_or_clear_newer_guard(setup, monkeypatch):
    repo, source, clock, cache, _ = setup
    original = source.fetch_tle_group
    newer = []
    def superseded(group):
        old = repo.refresh_status()["attempt_id"]
        repo.resume_refresh(old, clock.now())
        newer.append(repo.claim_download("satcat", clock.now(), timedelta(hours=12)))
        return original(group)
    monkeypatch.setattr(source, "fetch_tle_group", superseded)
    with pytest.raises(RuntimeError):
        cache.get_group("stations")
    assert repo.get_tle_group("stations") is None
    assert repo.refresh_status()["attempt_id"] == newer[0]


def test_local_corruption_does_not_trigger_an_automatic_download(setup):
    repo, source, clock, cache, _ = setup
    cache.get_group("stations")
    with repo.database.connect() as connection:
        connection.execute("UPDATE legacy_satellite_groups SET content=?", (b"damaged",))
    with pytest.raises(RuntimeError, match="Local satellite cache"):
        LegacySatelliteCache(repo, source, clock.now, clock.sleep).get_group("stations")
    assert source.group_calls == ["stations"]


def test_sgp4_results_and_tracks_unchanged_and_ownership_is_local(setup):
    repo, source, clock, cache, service = setup
    public = PublicCatalogService(repo, source, source, clock.now)
    public.sync_catalog()
    result = service.fetch_satellites(groups=("stations",))
    satellite = result[0]
    sat = Satrec.twoline2rv(LINE1, LINE2)
    from app.services.satellite_layer import _load_sgp4, _to_julian_parts
    _, jday = _load_sgp4()
    _, position, velocity = sat.sgp4(*_to_julian_parts(jday, clock.now().replace(microsecond=0)))
    assert list(satellite.position_km.model_dump().values()) == list(position)
    assert list(satellite.velocity_km_s.model_dump().values()) == list(velocity)
    assert satellite.object_id == "sat-00005" and satellite.category == "stations"
    assert satellite.owner_code == "US"
    tracks = service.fetch_satellite_orbit_tracks(groups=("stations",), sample_count=12)
    assert tracks[0].object_id == satellite.object_id and len(tracks[0].points) == 13
    assert tracks[0].reference_frame.startswith("Earth-centered TEME")
    assert source.group_calls == ["stations"]
    assert source.catalog_calls == 1 and source.element_calls == 0


def test_no_local_owner_stays_unknown_without_extra_requests(setup):
    _, source, _, _, service = setup
    satellite = service.fetch_satellites(groups=("stations",))[0]
    assert satellite.owner_code is None and satellite.owner_flag_emoji is None
    assert source.catalog_calls == 0 and source.element_calls == 0
    assert source.group_calls == ["stations"]


def test_status_cli_reports_group_attempts_without_downloading(setup, monkeypatch, capsys):
    repo, source, _, cache, _ = setup
    cache.get_group("stations")
    configure_cli(monkeypatch, repo, ["catalog-refresh-status"])
    pilot_ops.main()
    result = json.loads(capsys.readouterr().out)
    assert result["legacy_groups"][0]["resource"] == "gp:group:stations"
    assert result["download_attempted"] is False
    assert source.group_calls == ["stations"]


def test_application_injects_one_repository_and_transport():
    import app.main as main
    cache = main.satellite_service._cache
    assert cache.repository is main.public_catalog_service.repository
    assert cache.provider is main.public_catalog_service.catalog_provider
    assert cache.provider is main.public_catalog_service.elements_provider


def test_owner_routes_use_guarded_service_and_public_routes_stay_blocked(setup, monkeypatch):
    from fastapi import FastAPI
    import app.main as main
    from test_public_pilot import guarded, request
    _, source, _, _, service = setup
    monkeypatch.setattr(main, "satellite_service", service)
    app = FastAPI()
    app.add_api_route("/api/satellites", main.get_satellites)
    app.add_api_route("/api/satellites/orbit-tracks", main.get_satellite_orbit_tracks)
    status, _, body = request(app, "/api/satellites", query=b"groups=stations&limit=1")
    assert status == 200 and json.loads(body)["satellites"][0]["object_id"] == "sat-00005"
    status, _, body = request(app, "/api/satellites/orbit-tracks", query=b"groups=stations&samples=12")
    assert status == 200 and len(json.loads(body)["tracks"][0]["points"]) == 13
    assert source.group_calls == ["stations"]
    assert request(app, "/api/satellites", query=b"groups=unknown")[0] == 400
    for route in ("/api/satellites", "/api/satellites/orbit-tracks"):
        assert request(guarded(app), route)[0] == 403
    assert source.group_calls == ["stations"]


def test_round_robin_categories_and_duplicate_removal_preserved(setup):
    _, source, _, _, service = setup
    first = fix_checksum(LINE1[:2] + "00006" + LINE1[7:])
    second = fix_checksum(LINE2[:2] + "00006" + LINE2[7:])
    source.payloads["visual"] = TLE + f"SECOND FIXTURE\n{first}\n{second}\n".encode()
    values = service._fetch_tles(("stations", "visual", "stations"), 144)
    assert [(tle.catalog_id, tle.category) for tle in values] == [("00005", "stations"), ("00006", "visual")]
    assert service._fetch_tles(("visual", "stations"), 1)[0].category == "visual"
    assert source.group_calls == ["stations", "visual"]
