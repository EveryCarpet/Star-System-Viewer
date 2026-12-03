from __future__ import annotations

from contextlib import asynccontextmanager, suppress
import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Path as ApiPath, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from .config import get_settings
from .resource_paths import resource_root
from . import __version__
from .database import Database
from .models import (
    AsteroidBeltLayerResponse,
    CelestialObject,
    ObjectListResponse,
    OrbitTrailResponse,
    SatelliteLayerResponse,
    SatelliteOrbitTrackResponse,
    SimulationStateResponse,
    SmallBodyMetadataResponse,
    SyncResponse,
    SyncStatus,
)
from .repository import EphemerisRepository
from .public_catalog_api import create_public_catalog_router
from .services.public_catalog_provider import CelesTrakPublicProvider
from .services.public_catalog_repository import PublicCatalogRepository
from .services.public_catalog_service import PublicCatalogService
from .services.asteroid_belt import build_asteroid_belt_layer
from .services.ephemeris_provider import EphemerisProvider
from .services.controlled_ephemeris_provider import SHADOW_REPORT_LIMIT, SHADOW_INTERVAL_SECONDS
from .services.horizons_ephemeris import JplHorizonsEphemerisProvider, SMALL_BODY_OBJECT_IDS
from .services.jpl_api_client import JplApiClient
from .services.jpl_request_store import JplRequestStore
from .services.orbit_trail_service import OrbitTrailService
from .services.provider_selection import select_ephemeris_provider
from .services.satellite_layer import DEFAULT_SATELLITE_GROUPS, SatelliteLayerService
from .services.legacy_satellite_cache import LegacySatelliteCache
from .services.sbdb import JplSbdbService, generated_timestamp
from .services.simulation_state_service import SimulationStateService
from .services.sync_service import SyncService
from .simulation_time import SimulationTimeError, parse_utc_timestamp
from .viewer import VIEWER_HTML
from .pilot_policy import PublicPilotMiddleware, USAGE_EVENTS, viewer_csp
from .usage import UsageCounters

settings = get_settings()
database = Database(settings.database_path)
repository = EphemerisRepository(database)
jpl_request_store = JplRequestStore(database)
jpl_client = JplApiClient(jpl_request_store, settings.jpl_contact)
horizons_provider = JplHorizonsEphemerisProvider(jpl_client)
selected_ephemeris_provider = select_ephemeris_provider()
sbdb_service = JplSbdbService(jpl_client)
public_catalog_repository = PublicCatalogRepository(database)
public_catalog_provider = CelesTrakPublicProvider()
public_catalog_service = PublicCatalogService(public_catalog_repository, public_catalog_provider, public_catalog_provider)
satellite_service = SatelliteLayerService(LegacySatelliteCache(public_catalog_repository, public_catalog_provider))
sync_service = SyncService(repository, horizons_provider)
usage_counters = UsageCounters(database)
project_root = resource_root()
asset_directory = project_root / "public" / "assets"


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.initialize()
    jpl_request_store.initialize()
    public_catalog_repository.initialize()
    usage_counters.initialize()
    usage_counters.prune()
    if not settings.public_mode:
        sync_service.bootstrap_if_empty()
    async def prune_usage():
        while True:
            await asyncio.sleep(3600)
            try:
                await asyncio.to_thread(usage_counters.prune)
            except Exception as exc:
                logging.getLogger("ssv.operations").error("event=usage_cleanup_failed error_type=%s", type(exc).__name__)
    cleanup = asyncio.create_task(prune_usage())
    try:
        yield
    finally:
        cleanup.cancel()
        with suppress(asyncio.CancelledError):
            await cleanup
        close_provider = getattr(selected_ephemeris_provider, "close", None)
        if callable(close_provider):
            close_provider()


app = FastAPI(
    title=settings.app_name,
    version=__version__,
    summary="Backend API for heliocentric solar-system visualization",
    lifespan=lifespan,
    docs_url=None if settings.public_mode else "/docs",
    redoc_url=None if settings.public_mode else "/redoc",
    openapi_url=None if settings.public_mode else "/openapi.json",
)
if asset_directory.exists():
    app.mount("/assets", StaticFiles(directory=str(asset_directory)), name="assets")
app.include_router(create_public_catalog_router(public_catalog_service))

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


if settings.public_mode:
    app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=5)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(settings.allowed_hosts))
app.add_middleware(PublicPilotMiddleware, enabled=settings.public_mode,
                   requests_per_minute=settings.api_requests_per_minute, csp=viewer_csp(VIEWER_HTML))


@app.get("/api/app-config")
def app_config():
    return {"public_mode": settings.public_mode, "usage_enabled": settings.usage_enabled,
            "catalog_refresh_by_host": settings.public_mode}


@app.post("/api/usage/{event}", status_code=204)
def record_usage(event: str, request: Request):
    if event not in USAGE_EVENTS:
        raise HTTPException(404, "Unknown event")
    if (settings.usage_enabled and request.headers.get("SSV-Usage-Consent") == "1"
            and request.headers.get("DNT") != "1" and request.headers.get("Sec-GPC") != "1"):
        usage_counters.record(event)
    return Response(status_code=204)


@app.get("/ready", include_in_schema=False)
def readiness():
    if not repository.has_snapshot():
        raise HTTPException(503, "Host has not prepared the object cache.")
    return {"status": "ready"}


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def viewer_home() -> HTMLResponse:
    return HTMLResponse(VIEWER_HTML)


@app.get("/viewer", response_class=HTMLResponse, include_in_schema=False)
def viewer_page() -> HTMLResponse:
    return HTMLResponse(VIEWER_HTML)


@app.get("/catalog", include_in_schema=False)
def public_catalog_page():
    return FileResponse(asset_directory / "catalog" / "index.html")


@app.get("/about", include_in_schema=False)
def about_page():
    return FileResponse(asset_directory / "info" / "index.html")


@app.get("/api/objects", response_model=ObjectListResponse)
def list_objects() -> ObjectListResponse:
    return ObjectListResponse(
        generated_at_utc=datetime.now(timezone.utc),
        objects=sync_service.list_objects(),
    )


def get_ephemeris_provider() -> EphemerisProvider:
    return selected_ephemeris_provider


@app.get("/api/dev/ephemeris/shadow", include_in_schema=False)
def get_shadow_comparisons(request: Request, response: Response,
                           provider: EphemerisProvider = Depends(get_ephemeris_provider)):
    # Diagnostics read existing bounded records; this endpoint never triggers evaluation.
    if (settings.public_mode or getattr(provider, "mode", None) != "shadow"
            or request.client is None or request.client.host not in ("127.0.0.1", "::1")):
        raise HTTPException(404, "Not found")
    response.headers["Cache-Control"] = "no-store"
    return {"mode": "shadow", "max_records": SHADOW_REPORT_LIMIT,
            "minimum_interval_seconds": SHADOW_INTERVAL_SECONDS,
            "retention": "process memory only; cleared on restart", "reports": provider.shadow_reports()}


@app.get("/api/simulation/state", response_model=SimulationStateResponse)
def get_simulation_state(
    at_utc: str | None = Query(
        default=None,
        description=(
            "ISO 8601 UTC timestamp. An explicit Z or numeric offset is required. "
            "Defaults to the server's current UTC time."
        ),
        examples=["2026-08-28T16:00:00Z"],
    ),
    provider: EphemerisProvider = Depends(get_ephemeris_provider),
) -> SimulationStateResponse:
    try:
        requested_at_utc = (
            parse_utc_timestamp(at_utc)
            if at_utc is not None
            else datetime.now(timezone.utc)
        )
        return SimulationStateService(provider).state_at(requested_at_utc)
    except SimulationTimeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/objects/{object_id}", response_model=CelestialObject)
def get_object(
    object_id: str = ApiPath(
        ...,
        description="Object ID such as sun, earth, moon, mars, ceres, eros, alpha_centauri_system, alpha_centauri_a, alpha_centauri_b, proxima_centauri, proxima_centauri_b, or proxima_centauri_d.",
        examples=["earth"],
    ),
) -> CelestialObject:
    obj = sync_service.get_object(object_id)
    if obj is None:
        raise HTTPException(status_code=404, detail=f"Object '{object_id}' was not found.")
    return obj


@app.get("/api/orbits", response_model=OrbitTrailResponse)
def get_orbit_trails(
    objects: str | None = Query(
        default=None,
        description="Optional comma-separated object IDs. Defaults to planets, Moon, and selected small bodies.",
        examples=["mercury,venus,earth,mars,ceres"],
    ),
    at_utc: str | None = Query(
        default=None,
        description=(
            "UTC epoch at the center of each trajectory sampling window. "
            "An explicit Z or numeric offset is required."
        ),
        examples=["2026-08-28T16:00:00Z"],
    ),
    provider: EphemerisProvider = Depends(get_ephemeris_provider),
) -> OrbitTrailResponse:
    object_ids = {item.strip().lower() for item in objects.split(",") if item.strip()} if objects else None
    try:
        requested_at_utc = (
            parse_utc_timestamp(at_utc)
            if at_utc is not None
            else datetime.now(timezone.utc)
        )
        return OrbitTrailService(provider, horizons_provider).trails_at(
            requested_at_utc,
            object_ids,
            allow_remote=not settings.public_mode,
        )
    except SimulationTimeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to generate ephemeris trajectories: {exc}",
        ) from exc


@app.get("/api/asteroid-belt", response_model=AsteroidBeltLayerResponse)
def get_asteroid_belt_layer(
    particles: int = Query(default=720, ge=120, le=2400, description="Deterministic display-particle count for the derived main-belt guide."),
) -> AsteroidBeltLayerResponse:
    return build_asteroid_belt_layer(sample_count=particles)
@app.get("/api/small-bodies", response_model=SmallBodyMetadataResponse)
def get_small_body_metadata() -> SmallBodyMetadataResponse:
    try:
        bodies = sbdb_service.fetch_selected_small_bodies()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch JPL SBDB metadata: {exc}") from exc
    return SmallBodyMetadataResponse(generated_at_utc=generated_timestamp(), bodies=bodies)


def _parse_satellite_groups(groups: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in groups.split(",") if part.strip())


@app.get("/api/satellites", response_model=SatelliteLayerResponse)
def get_satellites(
    limit: int = Query(default=144, ge=1, le=240, description="Maximum CelesTrak satellites to propagate."),
    groups: str = Query(
        default=",".join(DEFAULT_SATELLITE_GROUPS),
        description="Comma-separated CelesTrak groups: stations, visual, weather, gps-ops, geo, science.",
    ),
) -> SatelliteLayerResponse:
    try:
        satellites = satellite_service.fetch_satellites(
            limit=limit,
            groups=_parse_satellite_groups(groups),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch CelesTrak satellite layer: {exc}") from exc
    return SatelliteLayerResponse(generated_at_utc=datetime.now(timezone.utc), satellites=satellites)


@app.get("/api/satellites/orbit-tracks", response_model=SatelliteOrbitTrackResponse)
def get_satellite_orbit_tracks(
    limit: int = Query(default=72, ge=1, le=160, description="Maximum CelesTrak satellite orbit tracks to propagate."),
    samples: int = Query(default=72, ge=12, le=180, description="Sample count per orbit track. One full period is sampled from the current TLE."),
    groups: str = Query(
        default=",".join(DEFAULT_SATELLITE_GROUPS),
        description="Comma-separated CelesTrak groups: stations, visual, weather, gps-ops, geo, science.",
    ),
) -> SatelliteOrbitTrackResponse:
    try:
        tracks = satellite_service.fetch_satellite_orbit_tracks(
            limit=limit,
            sample_count=samples,
            groups=_parse_satellite_groups(groups),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch CelesTrak satellite orbit tracks: {exc}") from exc
    return SatelliteOrbitTrackResponse(generated_at_utc=datetime.now(timezone.utc), tracks=tracks)

@app.post("/api/sync", response_model=SyncResponse)
def sync_objects() -> SyncResponse:
    return SyncResponse(sync_status=sync_service.run_manual_sync())


@app.get("/api/sync/status", response_model=SyncStatus)
def get_sync_status() -> SyncStatus:
    return sync_service.get_sync_status()


@app.get("/health", include_in_schema=False)
@app.get("/api/health")
def healthcheck() -> dict[str, str | list[str]]:
    return {"status": "ok", "small_bodies": sorted(SMALL_BODY_OBJECT_IDS)}
