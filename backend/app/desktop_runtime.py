"""Local-only desktop HTTP session, lifecycle and isolated persistent profile."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from http.cookies import CookieError, SimpleCookie
import json
import logging
import os
from pathlib import Path
import secrets
import socket
import sys
import threading
import time
from urllib.parse import parse_qs, urlsplit

from starlette.responses import JSONResponse, RedirectResponse
import uvicorn
from .resource_paths import resource_root

PROJECT_ROOT = resource_root()
DEFAULT_PORT = 8765
COOKIE_NAME = "ssv_desktop_session"


def default_profile() -> Path:
    if not getattr(sys, "frozen", False):
        return PROJECT_ROOT / "pilot-data" / "desktop"
    home = os.environ.get("LOCALAPPDATA")
    if not home or not Path(home).is_absolute():
        raise ValueError("LOCALAPPDATA must name an absolute local directory, or supply --profile.")
    # Independent of build/version/install path: upgrades must keep IndexedDB.
    return Path(home) / "StarSystemViewer" / "profile"


@dataclass(frozen=True)
class DesktopOptions:
    profile: Path = field(default_factory=default_profile)
    port: int = DEFAULT_PORT
    import_cache: Path | None = None

    @property
    def origin(self) -> str:
        return f"http://127.0.0.1:{self.port}"


def local_path(path: Path) -> Path:
    # This prototype must not silently put private application data in cloud storage.
    def reject_cloud(candidate):
        if any(part.lower().startswith("onedrive") for part in candidate.parts):
            raise ValueError("Choose a local path outside OneDrive for SSV desktop data.")
    reject_cloud(path)
    resolved = path.resolve()
    reject_cloud(resolved)
    return resolved


def prepare_profile(options: DesktopOptions) -> Path:
    if not 1024 <= options.port <= 65535:
        raise ValueError("Desktop port must be between 1024 and 65535.")
    profile = local_path(options.profile)
    profile.mkdir(parents=True, exist_ok=True)
    manifest = profile / "profile.json"
    expected = {"schema_version": 1, "origin": options.origin}
    if manifest.exists():
        if json.loads(manifest.read_text(encoding="utf-8")) != expected:
            raise ValueError("This profile belongs to a different origin/version. Keep its original port; "
                             "use another profile and saved-place export/import to migrate.")
    else:
        with manifest.open("x", encoding="utf-8") as handle:
            json.dump(expected, handle, indent=2)
    if options.import_cache is not None:
        from .pilot_ops import restore_database
        # Verified read-only source, exclusive destination creation; never merges/overwrites.
        restore_database(local_path(options.import_cache), profile / "science.sqlite3")
    return profile


def configure_desktop_environment(profile: Path) -> None:
    if "app.main" in sys.modules:
        raise RuntimeError("Launch desktop in a fresh process, not inside a running backend.")
    os.environ.update({
        "SOL_SYSTEM_VIEWER_DB_PATH": str(profile / "science.sqlite3"),
        "SOL_SYSTEM_VIEWER_CORS_ORIGINS": "",
        "SSV_PUBLIC_MODE": "1",
        "SSV_USAGE_ENABLED": "0",
        "SSV_ALLOWED_HOSTS": "127.0.0.1",
        "SSV_EPHEMERIS_MODE": "approximate",
        "SSV_EPHEMERIS_TARGETS": "sun,mercury,venus,earth,moon,mars,jupiter,saturn,uranus,neptune",
        "SSV_API_REQUESTS_PER_MINUTE": "600",
        "SSV_DEVELOPMENT": "0",
        "SSV_JPL_CONTACT": "",
    })
    from .config import get_settings
    get_settings.cache_clear()


def navigation_kind(url: str, origin: str) -> str:
    """Never let remote/file/javascript content enter the privileged app window."""
    try:
        target, home = urlsplit(url), urlsplit(origin)
        if target.username is not None or target.password is not None:
            return "blocked"
        if (target.scheme, target.hostname, target.port) == (home.scheme, home.hostname, home.port):
            return "internal"
        if target.scheme == "https" and target.hostname:
            return "external"
    except ValueError:
        pass
    return "blocked"


class DesktopSession:
    """Per-process cookie authentication; the stable origin stores private IndexedDB."""

    def __init__(self, app, origin: str):
        self.app = app
        self.origin = origin
        self.token = secrets.token_urlsafe(32)
        self.launch_path = "/_desktop/start/" + secrets.token_urlsafe(32)
        self.launched = False

    @property
    def launch_url(self):
        return self.origin + self.launch_path

    async def __call__(self, scope, receive, send):
        if scope["type"] == "lifespan":
            return await self.app(scope, receive, send)
        if scope["type"] != "http":
            return await send({"type": "websocket.close", "code": 1008})
        headers = dict(scope.get("headers", []))
        host = headers.get(b"host", b"").decode("latin-1")
        foreign = headers.get(b"origin", self.origin.encode()).decode("latin-1") != self.origin
        cross_site = headers.get(b"sec-fetch-site") == b"cross-site"
        if host != urlsplit(self.origin).netloc or foreign or cross_site:
            return await JSONResponse({"detail": "Desktop origin rejected."}, 403)(scope, receive, send)
        if scope["path"] == self.launch_path and scope["method"] == "GET" and not self.launched:
            self.launched = True
            response = RedirectResponse("/viewer", status_code=303,
                                        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})
            # HTTP is confined to loopback; do not send this cookie to a remote host.
            response.set_cookie(COOKIE_NAME, self.token, httponly=True, samesite="strict")
            return await response(scope, receive, send)
        cookie = SimpleCookie()
        try:
            cookie.load(headers.get(b"cookie", b"").decode("latin-1"))
            value = cookie[COOKIE_NAME].value if COOKIE_NAME in cookie else ""
            authenticated = secrets.compare_digest(value.encode(), self.token.encode())
        except (CookieError, ValueError, UnicodeError):
            authenticated = False
        if not authenticated:
            return await JSONResponse({"detail": "Open SSV using its desktop launcher."}, 401)(scope, receive, send)
        return await self.app(scope, receive, send)


class OfflineCatalog:
    """Supply initial display metadata without inventing a remote synchronization."""

    def __init__(self, main, satellite_service=None):
        from .models import CelestialObject, SyncStatus
        from .services.composition_catalog import composition_for_object
        from .services.horizons_ephemeris import BODY_DEFINITIONS
        from .services.simulation_state_service import SimulationStateService
        self.main = main
        self.satellite_service = satellite_service
        epoch = datetime.now(timezone.utc)
        state = SimulationStateService(main.selected_ephemeris_provider).state_at(epoch)
        definitions = {body.object_id: body for body in BODY_DEFINITIONS}
        self.objects = {}
        for body in state.objects:
            definition = definitions[body.object_id]
            notes = ("Desktop initial state calculated locally, not downloaded or remotely synced. "
                     + body.source.notes + " " + " ".join(state.limitations))
            obj = CelestialObject(
                **body.model_dump(exclude={"source", "data_quality"}),
                slug=definition.slug, radius_km=definition.radius_km,
                display_color_hex=definition.display_color_hex, sort_order=definition.sort_order,
                source=body.source.model_copy(update={"notes": notes}),
                data_quality=body.data_quality.model_copy(update={"summary": notes}),
                composition=composition_for_object(body.object_id, body.object_type.value),
                # Compatibility field: creation of this local snapshot, NOT upstream sync.
                last_synced_at_utc=epoch,
            )
            self.objects[obj.object_id] = obj.model_dump(mode="json")
        from .desktop_reference_data import load_reference
        try:
            reference = load_reference()
        except (OSError, ValueError):
            reference = None
            logging.getLogger("ssv.desktop").warning("Bundled lunar reference unavailable; planetary view remains usable.")
        if reference is not None:
            self.objects["moon"] = reference.moon.model_dump(mode="json")
        from .desktop_asteroid_data import load_asteroids
        try:
            asteroids = load_asteroids()
        except (OSError, ValueError):
            asteroids = None
            logging.getLogger("ssv.desktop").warning("Bundled asteroid references unavailable; other bodies remain usable.")
        if asteroids is not None:
            self.objects.update({obj.object_id: obj.model_dump(mode="json") for obj in asteroids.objects})
        self.asteroid_status = {"status": "available" if asteroids else "unavailable",
                               "count": len(asteroids.objects) if asteroids else 0,
                               "kind": "fixed_epoch_references_not_current_ephemerides"}
        self.reference_status = {
            "status": "available" if reference is not None else "unavailable",
            "kind": "fixed_epoch_reference_not_current_ephemeris",
            "epoch_utc": reference.moon.state_vector.epoch_utc.isoformat() if reference else None,
        }
        reference_message = (
            "Moon surface exploration uses a bundled fixed-epoch reference, not the current lunar position; "
            "its scientific epoch and source remain explicit. Supplemental objects require an imported cache."
            if reference else "Bundled lunar reference unavailable. Re-extract the complete app folder to restore it; "
            "the planetary view remains usable. Supplemental objects require an imported cache."
        )
        self.status = SyncStatus(
            status="idle", object_count=len(self.objects), source_count=1 + bool(reference) + bool(asteroids),
            message="Desktop offline start: locally calculated Sun and eight planetary display states. "
                    "No remote sync has occurred. " + reference_message
                    + (" Named asteroids use bundled fixed-epoch references, not current positions." if asteroids else "")
                    + " CelesTrak satellites load only on request; public GP data is cached for at least two hours.",
        ).model_dump(mode="json")

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] == "GET":
            path = scope["path"]
            if path in {"/api/satellites", "/api/satellites/orbit-tracks"}:
                return await self._satellites(scope, receive, send)
            payload = None
            status = 200
            if path == "/api/app-config":
                payload = {**self.main.app_config(), "desktop_mode": True,
                           "desktop_reference": self.reference_status, "desktop_asteroids": self.asteroid_status,
                           "satellite_overlay_enabled": True, "satellite_layer_format": "csv_omm"}
            elif not self.main.repository.has_snapshot():
                if path == "/api/objects":
                    payload = {"generated_at_utc": datetime.now(timezone.utc).isoformat(),
                               "objects": list(self.objects.values())}
                elif path.startswith("/api/objects/"):
                    payload = self.objects.get(path.removeprefix("/api/objects/"))
                    if payload is None:
                        payload, status = {"detail": "Object unavailable in this offline profile."}, 404
                elif path == "/api/sync/status":
                    payload = self.status
                elif path == "/ready":
                    payload = {"status": "ready", "data": "local approximate model; no imported cache",
                               "desktop_reference": self.reference_status}
            if payload is not None:
                return await JSONResponse(payload, status, headers={"Cache-Control": "no-store"})(
                    scope, receive, send)
        return await self.main.app(scope, receive, send)

    async def _satellites(self, scope, receive, send):
        from starlette.concurrency import run_in_threadpool
        from .services.desktop_satellites import CsvSatelliteCache, DesktopSatelliteService
        from .services.public_catalog_provider import LEGACY_SATELLITE_GROUPS
        try:
            raw = scope.get("query_string", b"")
            if len(raw) > 2048:
                raise ValueError("Satellite query too long.")
            query = parse_qs(raw.decode("ascii"), keep_blank_values=True, max_num_fields=4)
            if set(query) - {"limit", "groups", "samples"} or any(len(v) != 1 for v in query.values()):
                raise ValueError("Unsupported satellite query.")
            tracks = scope["path"].endswith("/orbit-tracks")
            limit = int(query.get("limit", ["72" if tracks else "144"])[0])
            samples = int(query.get("samples", ["72"])[0])
            groups = tuple(query.get("groups", [",".join(LEGACY_SATELLITE_GROUPS)])[0].split(","))
            if not 1 <= limit <= (160 if tracks else 240) or not 12 <= samples <= 180:
                raise ValueError("Satellite limit/samples outside permitted bounds.")
            if self.satellite_service is None:
                self.satellite_service = DesktopSatelliteService(CsvSatelliteCache(
                    self.main.public_catalog_repository, self.main.public_catalog_provider))
            if tracks:
                result = await run_in_threadpool(self.satellite_service.tracks, limit=limit, samples=samples, groups=groups)
            else:
                result = await run_in_threadpool(self.satellite_service.satellites, limit=limit, groups=groups)
            response = JSONResponse(result.model_dump(mode="json"), headers={"Cache-Control": "no-store"})
        except (ValueError, UnicodeError):
            response = JSONResponse({"detail": "Invalid satellite request or local source data."}, 400)
        except RuntimeError as exc:
            response = JSONResponse({"detail": str(exc)[:500]}, 503)
        except Exception:
            logging.getLogger("ssv.desktop").exception("Satellite layer failed; other viewing remains available.")
            response = JSONResponse({"detail": "Satellite layer unavailable. Planet and Moon viewing remains usable."}, 503)
        return await response(scope, receive, send)


def create_desktop_app(profile: Path, origin: str) -> DesktopSession:
    configure_desktop_environment(profile)
    from . import main
    return DesktopSession(OfflineCatalog(main), origin)


@contextmanager
def reserve_listener(port: int):
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if os.name == "nt":
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            listener.bind(("127.0.0.1", port))
            listener.listen(32)
        except OSError as exc:
            raise RuntimeError(
                f"SSV cannot use port {port}. Close the other SSV instance or service using it. "
                "The port was not changed, so your saved places remain on their original origin."
            ) from exc
        yield listener
    finally:
        listener.close()


class LocalServer:
    """Same-process server: the app owns it, so there is no detached server child."""

    def __init__(self, app, listener):
        self.listener = listener
        self.server = uvicorn.Server(uvicorn.Config(
            app, host="127.0.0.1", port=listener.getsockname()[1],
            loop="asyncio", http="h11", ws="none", access_log=False,
            log_config=None, log_level="warning", timeout_graceful_shutdown=3,
        ))
        self.error = None
        self.thread = threading.Thread(target=self._run, name="ssv-local-api", daemon=True)

    def _run(self):
        try:
            self.server.run(sockets=[self.listener])
        except BaseException as exc:
            self.error = exc

    def start(self, timeout=20):
        self.thread.start()
        deadline = time.monotonic() + timeout
        while not self.server.started:
            if self.error or not self.thread.is_alive():
                self.stop()
                raise RuntimeError("SSV's local backend failed to start. Check desktop.log.") from self.error
            if time.monotonic() >= deadline:
                self.stop()
                raise RuntimeError("SSV's local backend did not become ready within 20 seconds.")
            time.sleep(0.02)

    def stop(self):
        self.server.should_exit = True
        if self.thread.ident is not None:
            self.thread.join(6)
            if self.thread.is_alive():
                self.server.force_exit = True
                self.thread.join(2)
            if self.thread.is_alive():
                raise RuntimeError("The local backend did not shut down cleanly.")
