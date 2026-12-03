import asyncio
import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.config import get_settings
from app.database import Database
from app.pilot_ops import backup_database
from app.pilot_policy import PublicPilotMiddleware, RollingBudget, viewer_csp
from app.services.approximate_ephemeris_provider import ApproximateEphemerisProvider
from app.services.orbit_trail_service import OrbitTrailService
from app.usage import UsageCounters
from app.viewer import VIEWER_HTML


async def asgi_request(app, path="/api/test", method="GET", headers=(), query=b""):
    messages = []
    scope = {"type":"http", "asgi":{"version":"3.0"}, "http_version":"1.1",
             "scheme":"http", "server":("localhost",8001), "client":("127.0.0.1",12345),
             "method":method, "path":path, "raw_path":path.encode(), "root_path":"",
             "query_string":query, "headers":[(b"host", b"localhost"), *headers]}
    async def receive():
        return {"type":"http.request", "body":b"", "more_body":False}
    async def send(message):
        messages.append(message)
    await app(scope, receive, send)
    start = next(message for message in messages if message["type"] == "http.response.start")
    body = b"".join(message.get("body", b"") for message in messages if message["type"] == "http.response.body")
    return start["status"], dict(start["headers"]), body


def request(app, *args, **kwargs):
    return asyncio.run(asgi_request(app, *args, **kwargs))


def guarded(app=None, maximum=600):
    if app is None:
        async def app(scope, receive, send):
            await JSONResponse({"ok":True})(scope,receive,send)
    return PublicPilotMiddleware(app, True, maximum, viewer_csp(VIEWER_HTML))


@pytest.mark.parametrize("path", ["/api/sync", "/api/public-catalog/sync",
                                "/api/public-catalog/25544/sync-orbit/"])
def test_public_cannot_trigger_mutations(path):
    assert request(guarded(), path, "POST")[0] == 403


@pytest.mark.parametrize("path", ["/api/satellites", "/api/satellites/orbit-tracks/",
                                "/api/small-bodies"])
def test_legacy_remote_gets_disabled(path):
    assert request(guarded(), path)[0] == 403


@pytest.mark.parametrize("path", ["/assets/moon/source/raw.tif", "/assets/MOON/source/raw.tif",
                                "/assets/js/../moon/source/raw.tif",
                                "/assets/moon\\source\\raw.tif"])
def test_raw_assets_are_not_public(path):
    assert request(guarded(), path)[0] == 404


def test_headers_and_csp():
    status, headers, body = request(guarded(), "/viewer")
    assert status == 200
    csp = headers[b"content-security-policy"].decode()
    assert "'sha256-" in csp
    assert "unsafe-inline" not in csp.split("style-src")[0]
    assert "frame-ancestors 'none'" in csp
    assert headers[b"referrer-policy"] == b"no-referrer"
    assert headers[b"cache-control"] == b"no-store"
    assert request(guarded(), "/assets/js/share-links.mjs")[1][b"cache-control"] == b"no-cache"
    assert b"max-age=3600" in request(guarded(), "/assets/moon/textures/moon_color_8k.webp")[1][b"cache-control"]


def test_compressed_error_redaction_and_untrusted_host():
    async def broken(scope, receive, send):
        await JSONResponse({"detail":"secret" * 1000}, 502)(scope, receive, send)
    app = guarded(GZipMiddleware(broken, minimum_size=10))
    status, headers, body = request(app, headers=[(b"accept-encoding",b"gzip")])
    assert status == 502 and b"secret" not in body
    assert b"content-encoding" not in headers
    assert json.loads(body)["detail"].startswith("Temporarily")
    host_guard = TrustedHostMiddleware(guarded(), allowed_hosts=["allowed.example"])
    assert request(host_guard)[0] == 400


def test_api_budget_is_global_not_ip_tracking():
    now = [0.]
    budget = RollingBudget(2, lambda: now[0])
    assert budget.allow() and budget.allow() and not budget.allow()
    now[0] = 60.
    assert budget.allow()
    app = guarded(maximum=1)
    assert request(app)[0] == 200
    status, headers, _ = request(app)
    assert status == 429 and headers[b"retry-after"] == b"60"
    assert request(app, "/health")[0] == 200


def test_concurrent_api_budget():
    app = guarded()
    app.inflight = 4
    assert request(app)[0] == 429
    assert app.inflight == 4


def test_expensive_trajectory_budget_leaves_positions_available():
    app = guarded()
    for _ in range(12):
        assert request(app, "/api/orbits")[0] == 200
    assert request(app, "/api/orbits")[0] == 429
    assert request(app, "/api/simulation/state")[0] == 200


def test_url_and_usage_body_limits():
    assert request(guarded(), query=b"x"*2049)[0] == 414
    assert request(guarded(), "/api/usage/viewer_open", "POST", [(b"content-length",b"9")])[0] == 413
    assert request(guarded(), "/api/usage/viewer_open", "POST", [(b"transfer-encoding",b"chunked")])[0] == 413
    assert request(guarded(), "/api/usage/arbitrary-search-text", "POST")[0] == 403
    assert request(guarded(), "/api/usage/viewer_open", "POST")[0] == 200


def test_errors_do_not_leak_request_or_exception_text(caplog):
    async def broken(scope, receive, send):
        raise RuntimeError("secret-path-and-search")
    app = guarded(broken)
    status, _, body = request(app, query=b"private-query")
    assert status == 500 and b"secret" not in body
    assert "RuntimeError" in caplog.text
    assert "secret-path" not in caplog.text and "private-query" not in caplog.text
    assert app.inflight == 0
    async def downstream_error(scope, receive, send):
        await JSONResponse({"detail":"secret"}, 502)(scope,receive,send)
    assert b"secret" not in request(guarded(downstream_error))[2]


def test_public_orbits_do_not_query_horizons():
    remote = Mock()
    remote.fetch_orbit_trails.side_effect = AssertionError("Remote access")
    result = OrbitTrailService(ApproximateEphemerisProvider(), remote, major_sample_count=3).trails_at(
        datetime(2025,1,1,tzinfo=timezone.utc), {"earth", "ceres"}, allow_remote=False)
    assert len(result.trails) == 1
    remote.fetch_orbit_trails.assert_not_called()
    assert any("disabled" in warning for warning in result.warnings)


def test_public_startup_does_not_download(monkeypatch, tmp_path):
    import app.main as main
    database = Database(tmp_path / "empty.sqlite3")
    database.initialize()
    from app.repository import EphemerisRepository
    monkeypatch.setattr(main, "database", database)
    monkeypatch.setattr(main, "repository", EphemerisRepository(database))
    monkeypatch.setattr(main, "settings", replace(main.settings, public_mode=True))
    monkeypatch.setattr(main, "public_catalog_repository", Mock())
    from app.services.jpl_request_store import JplRequestStore
    monkeypatch.setattr(main, "jpl_request_store", JplRequestStore(database))
    monkeypatch.setattr(main, "usage_counters", Mock())
    bootstrap = Mock(side_effect=AssertionError("Remote startup"))
    monkeypatch.setattr(main.sync_service, "bootstrap_if_empty", bootstrap)
    monkeypatch.setattr(main, "selected_ephemeris_provider", Mock())
    async def run():
        async with main.lifespan(main.app):
            with pytest.raises(Exception) as error:
                main.readiness()
            assert error.value.status_code == 503
    asyncio.run(run())
    bootstrap.assert_not_called()


def test_usage_requires_opt_in_and_honors_privacy(monkeypatch):
    import app.main as main
    counters = Mock()
    monkeypatch.setattr(main, "usage_counters", counters)
    monkeypatch.setattr(main, "settings", replace(main.settings, usage_enabled=True))
    for headers in [[], [(b"ssv-usage-consent",b"1"),(b"dnt",b"1")],
                    [(b"ssv-usage-consent",b"1"),(b"sec-gpc",b"1")]]:
        main.record_usage("viewer_open", Request({"type":"http", "headers":headers}))
    counters.record.assert_not_called()
    main.record_usage("viewer_open", Request({"type":"http", "headers":[(b"ssv-usage-consent",b"1")]}))
    counters.record.assert_called_once_with("viewer_open")


def test_usage_stores_only_daily_totals_and_expires(tmp_path):
    database = Database(tmp_path / "usage.sqlite3")
    usage = UsageCounters(database)
    usage.initialize()
    now = datetime.now(timezone.utc)
    usage.record("viewer_open", now-timedelta(days=32))
    usage.record("object_selected", now)
    usage.record("object_selected", now)
    assert usage.report() == [{"utc_day":now.date().isoformat(),"event":"object_selected","count":2}]
    with pytest.raises(ValueError):
        usage.record("some private search")


def test_backup_restore_and_no_overwrite(tmp_path):
    database = Database(tmp_path / "source.sqlite3")
    # Minimal isolated fixture for backup integrity, no invented runtime astronomy data.
    with database.connect() as connection:
        connection.execute("CREATE TABLE object_records (name TEXT)")
        connection.execute("INSERT INTO object_records VALUES ('fixture')")
    usage = UsageCounters(database)
    usage.initialize()
    usage.record("viewer_open")
    destination = tmp_path / "backup.sqlite3"
    result = backup_database(database.database_path, destination, public_copy=True)
    assert result["objects"] == 1 and result["integrity"] == "ok"
    with Database(destination).connect() as connection:
        assert connection.execute("SELECT name FROM object_records").fetchone()[0] == "fixture"
        assert not connection.execute("SELECT name FROM sqlite_master WHERE name='usage_daily'").fetchall()
    with pytest.raises(FileExistsError):
        backup_database(database.database_path, destination)
    assert len(usage.report()) == 1


def test_public_config_rejects_wildcard_hosts(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("SSV_PUBLIC_MODE", "1")
    monkeypatch.setenv("SSV_ALLOWED_HOSTS", "*")
    try:
        with pytest.raises(ValueError, match="explicit"):
            get_settings()
    finally:
        get_settings.cache_clear()


def test_viewer_exposes_shared_entry_points_without_renderer_replacement():
    assert 'id="pilotHelp"' in VIEWER_HTML
    assert 'gazetteerId(item.link) === shared.lunar' in VIEWER_HTML
    assert 'if (objectIndex.has(shared.object)) navigateToObjectFromSearch' in VIEWER_HTML
    assert 'simulationClock.pause(Date.now())' in VIEWER_HTML


def test_about_page_is_available_under_public_policy_without_report_submission():
    import app.main as main
    assert any(getattr(route, "path", None) == "/about" for route in main.app.routes)
    app = FastAPI()
    app.get("/about")(main.about_page)
    status, headers, body = request(guarded(app), "/about")
    assert status == 200
    assert b"content-security-policy" in headers
    assert b'id="credits"' in body and b'id="report-bug"' in body
    assert b"Nothing is submitted or sent" in body
    assert b'<form' not in body  # JS failure must not submit free text through a default form.
    assert request(guarded(app), "/about", method="POST")[0] == 403


def test_about_credits_include_existing_stellar_sources_without_translating_identifiers():
    import app.main as main
    status, _, body = request(guarded(main.app), "/about")
    assert status == 200
    credits = body.split(b'<li id="stellar-source-credits"', 1)[1].split(b"</li>", 1)[0]
    assert b'data-i18n-skip=""' in credits and b'translate="no"' in credits
    assert b'<bdi dir="ltr">' in credits
    assert b'dir="ltr"' not in credits.split(b">", 1)[0]
    for url in (
        b"https://simbad.cds.unistra.fr/simbad/",
        b"https://opendatacommons.org/licenses/odbl/1-0/",
        b"https://exoplanetarchive.ipac.caltech.edu/docs/acknowledge.html",
        b"https://www.cosmos.esa.int/web/gaia/dr3-papers",
    ):
        assert b'href="' + url + b'"' in credits


def test_viewer_exposes_data_basis_without_changing_positions():
    assert "describeBodyData(object" in VIEWER_HTML
    assert 'id="catalogCoverage"' in VIEWER_HTML
    assert "simulationCalculationFailed = true" in VIEWER_HTML
    assert "simulationCalculationFailed = false" in VIEWER_HTML


def test_private_workspace_assets_are_served_without_a_write_api():
    import app.main as main
    for asset in ["workspace-model.mjs", "workspace-store.mjs", "surface-coordinates.mjs",
                  "saved-places.mjs", "saved-places.css"]:
        status, _, body = request(guarded(main.app), "/assets/js/" + asset)
        assert status == 200 and body
    assert not any(getattr(route, "path", "").startswith("/api/workspace") for route in main.app.routes)
    assert "pickLunarCoordinates(x,y,moonDisc,inverseRotateRelative)" in VIEWER_HTML
    assert "drawPersonalPins(point)" in VIEWER_HTML
    assert "privateSavedId" in VIEWER_HTML


def test_interface_language_assets_are_local_and_do_not_change_data_routes():
    import app.main as main
    for asset in ["i18n.mjs", "i18n.css", "ui-messages.mjs"]:
        status, _, body = request(guarded(main.app), "/assets/js/" + asset)
        assert status == 200 and body
    assert 'installLanguages(document.querySelector("aside"))' in VIEWER_HTML
    assert 'bodySearchNames(object.object_id, object.name)' in VIEWER_HTML
    assert '/assets/js/i18n.css' in VIEWER_HTML
