"""Synthetic/offline transport fixtures, not new scientific reference ephemerides."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from email.message import Message
from io import BytesIO
import json
from pathlib import Path
import socket
from threading import Barrier
import tomllib
from urllib.error import URLError
from urllib.request import HTTPSHandler, build_opener
from urllib.response import addinfourl

import pytest

from app import __version__, pilot_ops
from app.config import get_settings
from app.database import Database
from app.repository import EphemerisRepository
from app.services import horizons_ephemeris as horizons
from app.services import jpl_api_client as transport
from app.services import jpl_request_store as storage
from app.services.jpl_api_client import JplApiClient, RefuseJplRedirects
from app.services.jpl_request_store import JplRequestError, JplRequestStore
from app.services.mock_ephemeris import MockEphemerisProvider
from app.services.sbdb import JplSbdbService
from app.services.sync_service import SyncService

NOW = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
CONTACT = "operator@ssv-fixture.org"  # Test-only text, never used for a live request.


def payload(api="horizons", **extra):
    if api == "horizons":
        data = {"result": "$$SOE\n2461042.0,A.D. 2026-Jan-01 12:00:00.0000,1,2,3,4,5,6,\n$$EOE"}
    else:
        data = {"object": {"des": "1", "spkid": "2000001", "fullname": "1 Ceres"}, "phys_par": []}
    return {"signature": {"source": transport.APIS[api][1], "version": "1.3"}, **data, **extra}


class FakeOpener:
    def __init__(self):
        self.calls = []
        self.status = 200
        self.raw = json.dumps(payload()).encode()
        self.failure = None
        self.retry = None

    def open(self, request, timeout=45):
        self.calls.append(request)
        assert timeout == 45
        if self.failure:
            raise self.failure
        headers = Message()
        headers["Location"] = "https://example.invalid/never-follow?private=value"
        if self.retry:
            headers["Retry-After"] = self.retry
        response = addinfourl(BytesIO(self.raw), headers, request.full_url, self.status)
        response.msg = "fixture"
        return response


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("This test must not open network sockets")
    monkeypatch.setattr(socket, "create_connection", refuse)


@pytest.fixture
def client(tmp_path):
    store = JplRequestStore(Database(tmp_path / "isolated.sqlite3"))
    store.initialize()
    clock = [NOW]
    remote = FakeOpener()
    def sleep(seconds):
        assert 0 <= seconds <= 1
        clock[0] += timedelta(seconds=seconds)
    api = JplApiClient(store, CONTACT, now=lambda: clock[0], opener=remote, sleep=sleep)
    return api, store, remote, clock


def evaluate(client, api="horizons", **params):
    return client.evaluate(api, params or {"COMMAND": "399"}, lambda value: value)


@pytest.mark.parametrize("contact", ["", "REPLACE_WITH_EMAIL", "owner@example.com", "a@b.invalid", "x@y.test", "a@b.com\r\nPrivate: injected", "not-an-email"])
def test_unconfigured_or_invalid_contact_never_opens_network(client, contact):
    api, store, remote, _ = client
    api._contact = contact
    with pytest.raises(JplRequestError, match="SSV_JPL_CONTACT") as caught:
        evaluate(api)
    assert caught.value.code == "configuration"
    assert not remote.calls
    assert store.status()["guard"]["state"] == "ready"


def test_identity_matches_packaging_and_contact_is_not_returned_or_cached(client):
    api, store, remote, _ = client
    result = evaluate(api)
    assert remote.calls[0].get_header("User-agent") == f"Star-System-Viewer/{__version__} (+mailto:{CONTACT})"
    assert CONTACT not in json.dumps(result) + json.dumps(store.status())
    assert CONTACT not in repr(replace(get_settings(), jpl_contact=CONTACT))
    project = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text())
    assert __version__ == project["project"]["version"]


@pytest.mark.parametrize("status", [201, 204, 206, 301, 302, 303, 304, 307, 308, 400, 403, 429, 500, 503])
def test_real_urllib_error_and_redirect_chain_stops_after_one_request(client, status):
    api, store, remote, clock = client
    class FixtureHTTPS(HTTPSHandler):
        def https_open(self, request):
            return remote.open(request)
    api.opener = build_opener(RefuseJplRedirects(), FixtureHTTPS())
    remote.status = status
    with pytest.raises(JplRequestError) as caught:
        evaluate(api)
    assert caught.value.http_status == status
    assert len(remote.calls) == 1
    stopped = store.status()["guard"]
    assert stopped["state"] == "stopped" and stopped["http_status"] == status
    assert "private" not in stopped["reason"]
    clock[0] += timedelta(days=7)
    restarted = JplApiClient(store, CONTACT, now=lambda: clock[0], opener=remote)
    with pytest.raises(JplRequestError):
        evaluate(restarted, "sbdb", des="1")
    assert len(remote.calls) == 1


@pytest.mark.parametrize("mutation", ["version", "source", "missing_signature", "error", "ambiguous", "list", "bad_json", "nonfinite", "oversize"])
def test_invalid_payload_is_never_cached_and_does_not_leak_body(client, mutation):
    api, store, remote, _ = client
    data = payload()
    if mutation == "version":
        data["signature"]["version"] = "private-unreviewed-version"
    elif mutation == "source":
        data["signature"]["source"] = "private-wrong-service"
    elif mutation == "missing_signature":
        del data["signature"]
    elif mutation == "error":
        data["error"] = "private upstream diagnostics"
    elif mutation == "ambiguous":
        data["code"] = 300
    elif mutation == "list":
        data = []
    remote.raw = json.dumps(data).encode()
    if mutation == "bad_json":
        remote.raw = b"<html>private upstream body</html>"
    elif mutation == "nonfinite":
        remote.raw = b'{"unexpected":NaN}'
    elif mutation == "oversize":
        remote.raw = b"x" * (transport.MAX_RESPONSE_BYTES + 1)
    with pytest.raises(JplRequestError):
        evaluate(api)
    status = store.status()
    assert status["guard"]["state"] == "stopped"
    assert status["cached_responses"] == 0
    assert "private" not in status["guard"]["reason"]


@pytest.mark.parametrize("failure", [URLError("private network details"), TimeoutError("private timeout"), RuntimeError("private internal state")])
def test_transport_failure_preserves_previous_cache_and_sanitizes_diagnostics(client, failure):
    api, store, remote, _ = client
    original = evaluate(api)
    remote.failure = failure
    with pytest.raises(JplRequestError):
        evaluate(api, COMMAND="499")
    assert len(remote.calls) == 2
    assert evaluate(api) == original  # Exact cached query works while source stopped.
    assert store.status()["cached_responses"] == 1
    assert "private" not in store.status()["guard"]["reason"]


@pytest.mark.parametrize("header,wait", [("3600", 3600), ("Thu, 01 Jan 2026 14:00:00 GMT", 7200), ("nonsense", 900), ("-1", 900)])
def test_retry_after_survives_restart_and_operator_cannot_bypass_backoff(client, header, wait):
    api, store, remote, clock = client
    remote.status = 429
    remote.retry = header
    with pytest.raises(JplRequestError):
        evaluate(api)
    guard = store.status()["guard"]
    expected = NOW + timedelta(seconds=wait)
    assert datetime.fromisoformat(guard["retry_not_before_utc"]) == expected
    restarted_store = JplRequestStore(Database(store.database.database_path))
    restarted_store.initialize()
    with pytest.raises(ValueError):
        restarted_store.resume("stale-id", NOW)
    restarted_store.resume(guard["attempt_id"], NOW)
    with pytest.raises(JplRequestError) as caught:
        evaluate(api)
    assert caught.value.code == "backoff"
    assert len(remote.calls) == 1
    clock[0] = expected
    remote.status = 200
    evaluate(api)
    assert len(remote.calls) == 2 and store.status()["guard"]["state"] == "ready"


def test_exact_query_cache_is_persistent_private_and_does_not_mix_epochs_or_versions(client):
    api, store, remote, clock = client
    result = evaluate(api, TLIST="2026-Jan-01", COMMAND="399")
    restarted = JplApiClient(store, "", now=lambda: clock[0], opener=remote)
    assert evaluate(restarted, COMMAND="399", TLIST="2026-Jan-01") == result
    assert len(remote.calls) == 1
    with pytest.raises(JplRequestError, match="SSV_JPL_CONTACT"):
        evaluate(restarted, COMMAND="399", TLIST="2026-Jan-02")
    clock[0] += storage.CACHE_TTL
    with pytest.raises(JplRequestError, match="SSV_JPL_CONTACT"):
        evaluate(restarted, COMMAND="399", TLIST="2026-Jan-01")
    assert len(remote.calls) == 1


def test_cache_validation_error_never_causes_hidden_remote_fallback(client):
    api, store, remote, _ = client
    evaluate(api)
    with store.database.connect() as connection:
        connection.execute("UPDATE jpl_response_cache SET payload_json=?", (b"damaged local cache",))
    with pytest.raises(JplRequestError) as caught:
        evaluate(api)
    assert caught.value.code == "invalid_cache"
    assert len(remote.calls) == 1


def test_cache_entry_and_byte_limits(client, monkeypatch):
    _, store, _, clock = client
    monkeypatch.setattr(storage, "CACHE_MAX_ENTRIES", 2)
    monkeypatch.setattr(storage, "CACHE_MAX_BYTES", 100)
    for index, size in enumerate([30, 30, 30, 90]):
        clock[0] += timedelta(seconds=2)
        attempt, _ = store.claim("horizons", clock[0])
        store.succeed(attempt, str(index), "horizons", "1.3", b"x" * size, clock[0])
        assert store.status()["cached_responses"] <= 2
        assert store.status()["cached_payload_bytes"] <= 100
    assert store.cached("3", clock[0]) == b"x" * 90


def test_shared_lease_serializes_horizons_and_sbdb_across_instances(client):
    _, store, _, _ = client
    barrier = Barrier(2)
    def claim(api):
        separate = JplRequestStore(Database(store.database.database_path))
        barrier.wait(timeout=5)
        try:
            return separate.claim(api, NOW)[0]
        except JplRequestError:
            return None
    with ThreadPoolExecutor(max_workers=2) as executor:
        attempts = list(executor.map(claim, ["horizons", "sbdb"]))
    assert len([value for value in attempts if value]) == 1
    store.initialize()
    with pytest.raises(JplRequestError):
        store.claim("sbdb", NOW + timedelta(days=365))


def test_interruption_requires_review_and_stale_worker_cannot_clear_new_failure(client):
    api, store, remote, clock = client
    remote.failure = KeyboardInterrupt()
    with pytest.raises(KeyboardInterrupt):
        evaluate(api)
    old = store.status()["guard"]["attempt_id"]
    assert store.status()["guard"]["state"] == "in_progress"
    store.resume(old, NOW)
    new, _ = store.claim("sbdb", NOW)
    store.fail(old, JplRequestError("old", "Old fixture failure"), NOW)
    with pytest.raises(JplRequestError, match="stale"):
        store.succeed(old, "old", "horizons", "1.3", b"{}", NOW)
    assert store.status()["guard"]["attempt_id"] == new
    assert store.status()["cached_responses"] == 0


def test_horizons_parser_keeps_explicit_units_epoch_and_no_alternate_query(client):
    api, _, remote, _ = client
    provider = horizons.JplHorizonsEphemerisProvider(api)
    vector = provider._fetch_vector("399", NOW)
    assert vector.position_km == (1, 2, 3) and vector.velocity_km_s == (4, 5, 6)
    assert vector.epoch_utc == NOW
    assert "TIME_TYPE=UT" in remote.calls[0].full_url
    remote.status = 503
    with pytest.raises(JplRequestError):
        provider._fetch_vector("499", NOW)
    assert len(remote.calls) == 2
    assert all("START_TIME" not in request.full_url for request in remote.calls)


@pytest.mark.parametrize("result", [
    "$$SOE\n1,A.D. 2026-Jan-01 12:00:00 TDB,1,2,3,4,5,6,\n$$EOE",
    "$$SOE\n1,garbled epoch,1,2,3,4,5,6,\n$$EOE",
    "$$SOE\n1,A.D. 2026-Jan-01 00:00:00,1,2,3,4,5,6,\n$$EOE",
    "$$SOE\n1,A.D. 2026-Jan-01 12:00:00,NaN,2,3,4,5,6,\n$$EOE",
    "private query error without table",
])
def test_bad_vectors_do_not_enter_cache_or_acquire_fake_epoch(client, result):
    api, store, remote, _ = client
    remote.raw = json.dumps(payload(result=result)).encode()
    with pytest.raises(JplRequestError):
        horizons.JplHorizonsEphemerisProvider(api)._fetch_vector("399", NOW)
    assert store.status()["cached_responses"] == 0
    assert store.status()["guard"]["state"] == "stopped"


def test_supplemental_trails_use_requested_epoch_not_an_undefined_now():
    class Client:
        def evaluate(self, api, params, parse):
            assert api == "horizons"
            assert params["START_TIME"] == "2025-Dec-17"
            assert params["STOP_TIME"] == "2026-Jan-16"
            return parse(payload())
    trails = horizons.JplHorizonsEphemerisProvider(Client()).fetch_orbit_trails({"phobos"}, NOW)
    assert len(trails) == 1 and trails[0].requested_at_utc == NOW
    assert trails[0].points[0].epoch_utc == NOW


@pytest.mark.parametrize("bad", [False, True])
def test_sbdb_uses_shared_transport_and_rejects_wrong_target(client, bad):
    api, store, remote, _ = client
    data = payload("sbdb")
    if bad:
        data["object"]["des"] = "4"
    remote.raw = json.dumps(data).encode()
    service = JplSbdbService(api)
    if bad:
        with pytest.raises(JplRequestError):
            service.fetch_small_body("ceres", "1")
        assert store.status()["cached_responses"] == 0
    else:
        body = service.fetch_small_body("ceres", "1")
        assert body.spk_id == "2000001" and body.physical_parameters == []
        assert body.source.provider_url == transport.APIS["sbdb"][0]


class FrozenDateTime(datetime):
    @classmethod
    def now(cls, tz=None):
        return NOW


def test_failed_batch_preserves_snapshot_and_prior_success_time(client, monkeypatch):
    api, store, remote, _ = client
    db = store.database
    db.initialize()
    repo = EphemerisRepository(db)
    prior = SyncService(repo, MockEphemerisProvider()).run_manual_sync()
    before = [obj.model_dump_json() for obj in repo.fetch_objects()]
    monkeypatch.setattr(horizons, "datetime", FrozenDateTime)
    original_open = remote.open
    def second_fails(request, timeout):
        if remote.calls:
            remote.status = 503
        return original_open(request, timeout)
    remote.open = second_fails
    result = SyncService(repo, horizons.JplHorizonsEphemerisProvider(api)).run_manual_sync()
    assert result.status == "error" and len(remote.calls) == 2
    assert result.last_successful_sync_at_utc == prior.last_successful_sync_at_utc
    assert [obj.model_dump_json() for obj in repo.fetch_objects()] == before
    assert store.status()["cached_responses"] == 1


def configure_cli(monkeypatch, store, args):
    monkeypatch.setattr(pilot_ops, "get_settings", lambda: replace(get_settings(), database_path=store.database.database_path, jpl_contact=CONTACT))
    monkeypatch.setattr("sys.argv", ["pilot_ops", *args])


def test_cli_status_recovery_are_local_and_do_not_reveal_contact(client, monkeypatch, capsys):
    api, store, remote, _ = client
    remote.status = 503
    with pytest.raises(JplRequestError):
        evaluate(api)
    attempt = store.status()["guard"]["attempt_id"]
    configure_cli(monkeypatch, store, ["jpl-refresh-status"])
    pilot_ops.main()
    output = capsys.readouterr().out
    assert CONTACT not in output
    assert json.loads(output)["contact_configured"] is True
    configure_cli(monkeypatch, store, ["resume-jpl-refresh", "--attempt-id", attempt])
    with pytest.raises(SystemExit) as error:
        pilot_ops.main()
    assert error.value.code == 2
    configure_cli(monkeypatch, store, ["resume-jpl-refresh", "--attempt-id", attempt,
                                    "--acknowledge-source-review", "--confirm-no-active-refresh"])
    pilot_ops.main()
    result = json.loads(capsys.readouterr().out)
    assert result["download_attempted"] is False and result["guard"]["state"] == "ready"
    assert result["guard"]["retry_not_before_utc"] is not None
    assert len(remote.calls) == 1


def test_application_shares_one_client_and_has_no_remote_recovery_route():
    from app import main
    assert main.horizons_provider.client is main.sbdb_service.client is main.jpl_client
    assert not any("resume-jpl" in getattr(route, "path", "") for route in main.app.routes)


def test_cli_failed_natural_refresh_aborts_before_catalog_or_next_body(client, monkeypatch, capsys):
    api, store, remote, _ = client
    remote.status = 503
    monkeypatch.setattr(transport, "JplApiClient", lambda *args: api)
    monkeypatch.setattr(horizons, "datetime", FrozenDateTime)
    from app.services.public_catalog_provider import CelesTrakPublicProvider
    def forbidden(*args):
        pytest.fail("Catalog must not run after natural-object refresh failed")
    monkeypatch.setattr(CelesTrakPublicProvider, "fetch_catalog", forbidden)
    configure_cli(monkeypatch, store, ["refresh", "--natural-objects", "--catalog"])
    with pytest.raises(SystemExit) as error:
        pilot_ops.main()
    assert error.value.code == 1 and len(remote.calls) == 1
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "error" and CONTACT not in result["message"]


def test_public_configuration_never_exposes_operator_contact(monkeypatch):
    from app import main
    monkeypatch.setattr(main, "settings", replace(main.settings, jpl_contact=CONTACT))
    assert CONTACT not in json.dumps(main.app_config())


def test_missing_contact_sync_keeps_a_good_snapshot_and_never_fetches(client):
    api, store, remote, _ = client
    db = store.database
    db.initialize()
    repo = EphemerisRepository(db)
    SyncService(repo, MockEphemerisProvider()).run_manual_sync()
    before = [body.model_dump_json() for body in repo.fetch_objects()]
    api._contact = ""
    result = SyncService(repo, horizons.JplHorizonsEphemerisProvider(api)).run_manual_sync()
    assert result.status == "error" and "SSV_JPL_CONTACT" in result.message
    assert remote.calls == []
    assert before == [body.model_dump_json() for body in repo.fetch_objects()]
