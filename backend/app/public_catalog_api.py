from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from .services.public_catalog_provider import catalog_id
from .services.public_catalog_service import PublicCatalogService
from .simulation_time import parse_utc_timestamp


def create_public_catalog_router(service: PublicCatalogService) -> APIRouter:
    """One injected service for all catalog routes; GETs never call remote sources."""
    router = APIRouter(prefix="/api/public-catalog", tags=["Public artificial-object catalog"])

    @router.get("/status")
    def status():
        return service.repository.status()

    @router.post("/sync")
    def sync():
        return service.sync_catalog()

    @router.get("")
    def search(
        q: str = Query(default="", max_length=160),
        object_type: Literal["spacecraft", "rocket_body", "debris", "unknown"] | None = None,
        activity: Literal["active", "inactive", "unknown", "not_applicable", "decayed"] | None = None,
        owner: str | None = Query(default=None, max_length=20),
        center: str = Query(default="EA", max_length=20, description="EA for Earth; empty for all catalog centers."),
        unavailable: bool = False,
        include_decayed: bool = False,
        limit: int = Query(default=50, ge=1, le=100),
        offset: int = Query(default=0, ge=0, le=1000000),
    ):
        return service.repository.search(q, object_type, activity, owner, center, unavailable, limit, offset, include_decayed)

    @router.post("/{identifier}/sync-orbit")
    def sync_orbit(identifier: str):
        try:
            return service.sync_elements(catalog_id(identifier))
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except LookupError as exc:
            raise HTTPException(404, str(exc)) from exc

    @router.get("/{identifier}/state")
    def state(identifier: str, at_utc: str | None = None):
        try:
            epoch = parse_utc_timestamp(at_utc) if at_utc else datetime.now(timezone.utc)
            return service.inspect(catalog_id(identifier), epoch)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        except LookupError as exc:
            raise HTTPException(404, str(exc)) from exc

    return router
