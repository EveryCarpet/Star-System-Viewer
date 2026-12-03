import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from starlette.responses import JSONResponse

from app.database import Database
from app.desktop_runtime import (
    COOKIE_NAME, DesktopOptions, DesktopSession, LocalServer, OfflineCatalog,
    PROJECT_ROOT, local_path, navigation_kind, prepare_profile, reserve_listener,
)
from app.repository import EphemerisRepository
from app.services.provider_selection import ProviderConfiguration, select_ephemeris_provider
from app.services.simulation_state_service import SimulationStateService


def request(app, path="/health", headers=(), method="GET"):
    async def run():
        messages = []
        scope = {
            "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
            "scheme": "http", "method": method, "path": path, "raw_path": path.encode(),
            "query_string": b"", "root_path": "", "client": ("127.0.0.1", 10),
            "server": ("127.0.0.1", 8765),
            "headers": [(b"host", b"127.0.0.1:8765"), *headers],
        }
        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}
        async def send(message):
            messages.append(message)
        await app(scope, receive, send)
        start = next(message for message in messages if message["type"] == "http.response.start")
        return start["status"], dict(start["headers"]), b"".join(
            message.get("body", b"") for message in messages if message["type"] == "http.response.body")
    return asyncio.run(run())


async def ok_app(scope, receive, send):
    await JSONResponse({"ok": True})(scope, receive, send)


def test_profile_persists_and_rejects_origin_change(tmp_path):
    options = DesktopOptions(tmp_path / "profile", 8765)
    profile = prepare_profile(options)
    marker = profile / "private-fixture.txt"
    marker.write_text("retain")
    assert prepare_profile(options) == profile
    with pytest.raises(ValueError, match="original port"):
        prepare_profile(DesktopOptions(profile, 8766))
    assert marker.read_text() == "retain"


@pytest.mark.parametrize("port", [0, 80, 65536])
def test_invalid_port(port, tmp_path):
    with pytest.raises(ValueError, match="port"):
        prepare_profile(DesktopOptions(tmp_path, port))


def test_cloud_path_rejected_before_access():
    with pytest.raises(ValueError, match="OneDrive"):
        local_path(Path("OneDrive") / "do-not-access")


@pytest.mark.parametrize(("url", "expected"), [
    ("http://127.0.0.1:8765/viewer?object=earth", "internal"),
    ("http://127.0.0.1:8765/catalog#saved=test", "internal"),
    ("http://127.0.0.1:8766/viewer", "blocked"),
    ("http://127.0.0.1.evil.example:8765/", "blocked"),
    ("https://ssd.jpl.nasa.gov/", "external"),
    ("https://user:secret@example.org/", "blocked"),
    ("javascript:alert(1)", "blocked"), ("file:///C:/private.txt", "blocked"),
    ("data:text/html,test", "blocked"), ("https://[invalid", "blocked"),
])
def test_navigation_policy(url, expected):
    assert navigation_kind(url, "http://127.0.0.1:8765") == expected


def test_session_authentication_and_one_use_bootstrap():
    session = DesktopSession(ok_app, "http://127.0.0.1:8765")
    assert request(session)[0] == 401
    status, headers, _ = request(session, session.launch_path)
    assert status == 303
    assert b"HttpOnly" in headers[b"set-cookie"] and b"SameSite=strict" in headers[b"set-cookie"]
    assert headers[b"location"] == b"/viewer"
    assert request(session, session.launch_path)[0] == 401
    auth = [(b"cookie", f"{COOKIE_NAME}={session.token}".encode())]
    assert request(session, headers=auth)[0] == 200
    restarted = DesktopSession(ok_app, session.origin)
    assert request(restarted, headers=auth)[0] == 401


@pytest.mark.parametrize("header", [
    (b"host", b"evil.example"), (b"origin", b"https://evil.example"),
    (b"origin", b"null"), (b"sec-fetch-site", b"cross-site"),
])
def test_cross_origin_requests_rejected(header):
    session = DesktopSession(ok_app, "http://127.0.0.1:8765")
    auth = (b"cookie", f"{COOKIE_NAME}={session.token}".encode())
    assert request(session, headers=[auth, header])[0] == 403
    assert request(session, session.launch_path, headers=[header])[0] == 403


def test_cookie_corruption_fails_closed():
    session = DesktopSession(ok_app, "http://127.0.0.1:8765")
    assert request(session, headers=[(b"cookie", b"ssv_desktop_session=\xff")])[0] == 401


def catalog_fixture(tmp_path):
    database = Database(tmp_path / "cache.sqlite3")
    database.initialize()
    provider = select_ephemeris_provider(configuration=ProviderConfiguration())
    main = SimpleNamespace(
        selected_ephemeris_provider=provider, repository=EphemerisRepository(database),
        app=ok_app, app_config=lambda: {"public_mode": True, "usage_enabled": False},
    )
    return OfflineCatalog(main)


def test_empty_cache_has_real_approximate_states_and_honest_metadata(tmp_path):
    catalog = catalog_fixture(tmp_path)
    status, _, raw = request(catalog, "/api/objects")
    assert status == 200
    objects = json.loads(raw)["objects"]
    from app.services.horizons_ephemeris import SMALL_BODY_OBJECT_IDS
    assert {body["object_id"] for body in objects} == {
        "sun", "mercury", "venus", "earth", "moon", "mars", "jupiter", "saturn", "uranus", "neptune"} | SMALL_BODY_OBJECT_IDS
    epoch = datetime.fromisoformat(objects[0]["state_vector"]["epoch_utc"])
    expected = SimulationStateService(catalog.main.selected_ephemeris_provider).state_at(epoch)
    expected_by_id = {obj.object_id: obj for obj in expected.objects}
    for body in objects:
        if body["object_id"] in SMALL_BODY_OBJECT_IDS:
            assert body["reference_only"] and "not current" in body["data_quality"]["label"]
            continue
        if body["object_id"] == "moon":
            assert body["reference_parent"]["object_id"] == "earth"
            assert "not current" in body["source"]["name"]
            continue
        assert body["state_vector"] == expected_by_id[body["object_id"]].state_vector.model_dump(mode="json")
        assert body["state_vector"]["velocity_km_s"] is None
        assert "not downloaded or remotely synced" in body["source"]["notes"]
    earth = next(body for body in objects if body["object_id"] == "earth")
    assert "barycenter" in earth["state_vector"]["target_definition"]
    assert "barycenter" in earth["source"]["notes"]
    assert not catalog.main.repository.has_snapshot(), "Do not persist a pretend remote sync."
    status = json.loads(request(catalog, "/api/sync/status")[2])
    assert status["last_successful_sync_at_utc"] is None
    assert request(catalog, "/api/objects/moon")[0] == 200
    assert request(catalog, "/ready")[0] == 200
    assert json.loads(request(catalog, "/api/app-config")[2])["desktop_mode"] is True


def test_existing_cache_is_not_replaced(tmp_path):
    catalog = catalog_fixture(tmp_path)
    catalog.main.repository.has_snapshot = lambda: True
    assert json.loads(request(catalog, "/api/objects")[2]) == {"ok": True}


@pytest.mark.parametrize("failure", [OSError("missing"), ValueError("corrupt")])
def test_reference_failure_preserves_offline_planetary_view(tmp_path, monkeypatch, failure):
    def fail():
        raise failure
    monkeypatch.setattr("app.desktop_reference_data.load_reference", fail)
    catalog = catalog_fixture(tmp_path)
    objects = json.loads(request(catalog, "/api/objects")[2])["objects"]
    assert len(objects) == 27
    assert "moon" not in {obj["object_id"] for obj in objects}
    config = json.loads(request(catalog, "/api/app-config")[2])
    assert config["desktop_reference"]["status"] == "unavailable"
    assert json.loads(request(catalog, "/api/sync/status")[2])["last_successful_sync_at_utc"] is None
    assert request(catalog, "/ready")[0] == 200
    assert not catalog.main.repository.has_snapshot()


def test_import_refuses_existing_destination(tmp_path):
    from app.models import CelestialObject, SyncStatus
    catalog = catalog_fixture(tmp_path)
    catalog.main.repository.replace_snapshot(
        [CelestialObject.model_validate(obj) for obj in catalog.objects.values() if not obj.get("reference_parent") and not obj.get("reference_only")],
        SyncStatus(status="idle"))
    source = tmp_path / "cache.sqlite3"
    original = source.read_bytes()
    profile = tmp_path / "destination"
    options = DesktopOptions(profile, import_cache=source)
    prepare_profile(options)
    assert (profile / "science.sqlite3").exists()
    assert source.read_bytes() == original
    with pytest.raises(FileExistsError):
        prepare_profile(options)
    assert source.read_bytes() == original


def test_listener_conflict_does_not_select_another_port():
    with reserve_listener(0) as listener:
        port = listener.getsockname()[1]
        with pytest.raises(RuntimeError, match="port was not changed"):
            with reserve_listener(port):
                pass
    with reserve_listener(port):
        pass


def test_server_start_stop_releases_socket():
    from fastapi import FastAPI
    app = FastAPI()
    with reserve_listener(0) as listener:
        port = listener.getsockname()[1]
        server = LocalServer(app, listener)
        server.start()
        assert server.thread.is_alive()
        server.stop()
        assert not server.thread.is_alive()
    with reserve_listener(port):
        pass


def test_native_settings_and_lifecycle_with_fake_window(monkeypatch, tmp_path):
    import app.desktop as desktop
    class Event:
        def __iadd__(self, handler):
            return self
    window = SimpleNamespace(events=SimpleNamespace(initialized=Event(), before_show=Event()))
    fake = SimpleNamespace(settings={}, create_window=Mock(return_value=window), start=Mock())
    server = Mock()
    monkeypatch.setattr(desktop, "require_webview_runtime", lambda: None)
    monkeypatch.setitem(sys.modules, "webview", fake)
    monkeypatch.setattr(desktop, "create_desktop_app", lambda *_: SimpleNamespace(launch_url="http://127.0.0.1/"))
    monkeypatch.setattr(desktop, "LocalServer", lambda *_: server)
    desktop.run_desktop(DesktopOptions(tmp_path))
    assert fake.start.call_args.kwargs["private_mode"] is False
    assert fake.start.call_args.kwargs["gui"] == "edgechromium"
    assert fake.start.call_args.kwargs["storage_path"] == str(tmp_path / "webview")
    assert fake.settings["ALLOW_FILE_URLS"] is False
    server.start.assert_called_once()
    server.stop.assert_called_once()
    fake.start.side_effect = RuntimeError("native startup failed")
    with pytest.raises(RuntimeError, match="native startup"):
        desktop.run_desktop(DesktopOptions(tmp_path))
    assert server.stop.call_count == 2
    log = (tmp_path / "desktop.log").read_text(encoding="utf-8")
    assert "Desktop startup/runtime failed" in log
    assert "Traceback" in log and "native startup failed" in log


def test_desktop_records_early_app_failure_before_detaching_handler(monkeypatch, tmp_path):
    import logging
    import app.desktop as desktop
    monkeypatch.setattr(desktop, "require_webview_runtime", lambda: None)
    monkeypatch.setitem(sys.modules, "webview", SimpleNamespace())
    def missing_resource(*args):
        raise FileNotFoundError("synthetic missing resource")
    monkeypatch.setattr(desktop, "create_desktop_app", missing_resource)
    handlers = list(logging.getLogger().handlers)
    with pytest.raises(FileNotFoundError, match="synthetic"):
        desktop.run_desktop(DesktopOptions(tmp_path))
    assert logging.getLogger().handlers == handlers
    log = (tmp_path / "desktop.log").read_text(encoding="utf-8")
    assert "FileNotFoundError: synthetic missing resource" in log
    with reserve_listener(8765):
        pass


def test_full_desktop_app_offline_in_fresh_process(tmp_path):
    # Imports are process-scoped, matching a real launch. Block external sockets so
    # startup or an endpoint cannot hide accidental provider requests.
    code = r'''
import asyncio, json, socket
from pathlib import Path
from app.desktop_runtime import create_desktop_app, COOKIE_NAME
from tests.test_desktop import request
original = socket.socket.connect
external_attempts = []
def guarded(sock, address):
    if isinstance(address, tuple) and address[0] not in ("127.0.0.1", "::1"):
        external_attempts.append(address)
        raise AssertionError("External connection attempted")
    return original(sock, address)
socket.socket.connect = guarded
app = create_desktop_app(Path(__import__("sys").argv[1]), "http://127.0.0.1:8765")
from app import main
async def run():
    async with main.app.router.lifespan_context(main.app):
        headers=[(b"cookie", f"{COOKIE_NAME}={app.token}".encode())]
        # Request helper runs its own event loop; invoke it off the lifespan loop.
        checks=[("/health","GET",200),("/viewer","GET",200),("/ready","GET",200),
                ("/api/objects","GET",200),("/api/simulation/state","GET",200),
                ("/api/sync","POST",403),("/api/small-bodies","GET",403)]
        for path,method,status in checks:
            result=await asyncio.to_thread(request, app, path, headers, method)
            assert result[0]==status, (path,result[0])
        assert main.settings.public_mode and not main.settings.usage_enabled
        assert main.selected_ephemeris_provider.mode=="approximate"
        assert not external_attempts, "Startup or an endpoint attempted remote retrieval"
asyncio.run(run())
print("offline launch passed")
'''
    completed = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path)], cwd=PROJECT_ROOT / "backend",
        capture_output=True, text=True, timeout=30,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
