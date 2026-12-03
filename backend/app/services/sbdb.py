from __future__ import annotations

from datetime import datetime, timezone

from .jpl_api_client import JplJsonClient

from ..models import (
    DataQualityBadge,
    SmallBodyMetadata,
    SmallBodyPhysicalParameter,
    SourceRecord,
    SourceTier,
)

SBDB_API_URL = "https://ssd-api.jpl.nasa.gov/sbdb.api"

SELECTED_SMALL_BODIES: tuple[tuple[str, str], ...] = (
    ("ceres", "1"),
    ("pallas", "2"),
    ("juno", "3"),
    ("vesta", "4"),
    ("hygiea", "10"),
    ("psyche", "16"),
    ("lutetia", "21"),
    ("ida", "243"),
    ("mathilde", "253"),
    ("davida", "511"),
    ("interamnia", "704"),
    ("gaspra", "951"),
    ("itokawa", "25143"),
    ("didymos", "65803"),
    ("apophis", "99942"),
    ("bennu", "101955"),
    ("ryugu", "162173"),
    ("eros", "433"),
)


def sbdb_source_record() -> SourceRecord:
    return SourceRecord(
        source_id="jpl-sbdb",
        name="JPL Small-Body Database metadata",
        provider="NASA/JPL Small-Body Database API",
        provider_url="https://ssd-api.jpl.nasa.gov/sbdb.api",
        license_name="NASA/JPL public API output",
        tier=SourceTier.authoritative,
        badge_label="JPL SBDB",
        notes="Physical and descriptive small-body metadata fetched from the NASA/JPL Small-Body Database API.",
    )


class JplSbdbService:
    def __init__(self, client: JplJsonClient):
        self.client = client

    def fetch_selected_small_bodies(self) -> list[SmallBodyMetadata]:
        return [self.fetch_small_body(object_id, designation) for object_id, designation in SELECTED_SMALL_BODIES]

    def fetch_small_body(self, object_id: str, designation: str) -> SmallBodyMetadata:
        params = {"des": designation, "phys-par": "1"}
        return self.client.evaluate("sbdb", params, lambda payload: _parse_small_body(payload, object_id, designation))


def _parse_small_body(payload: dict, object_id: str, designation: str) -> SmallBodyMetadata:
    source = sbdb_source_record()
    obj = payload.get("object")
    if not isinstance(obj, dict) or str(obj.get("des")) != designation or not obj.get("spkid"):
        raise ValueError("SBDB did not return the requested unambiguous object.")
    orbit_class = obj.get("orbit_class", {})
    orbit_class_name = orbit_class.get("name") if isinstance(orbit_class, dict) else None
    physical_parameters = payload.get("phys_par", [])
    if not isinstance(physical_parameters, list) or any(not isinstance(item, dict) for item in physical_parameters):
        raise ValueError("SBDB physical parameters are malformed.")
    return SmallBodyMetadata(
        object_id=object_id,
        name=str(obj.get("fullname") or obj.get("shortname") or designation),
        source=source,
        data_quality=DataQualityBadge(
            label=source.badge_label,
            tier=source.tier,
            summary=source.notes,
        ),
        orbit_class=orbit_class_name,
        spk_id=str(obj.get("spkid")) if obj.get("spkid") is not None else None,
        physical_parameters=[_parse_physical_parameter(parameter) for parameter in physical_parameters],
    )


def _parse_physical_parameter(parameter: object) -> SmallBodyPhysicalParameter:
    item = parameter if isinstance(parameter, dict) else {}
    return SmallBodyPhysicalParameter(
        name=str(item.get("name") or "unknown"),
        title=str(item.get("title")) if item.get("title") is not None else None,
        value=str(item.get("value") or ""),
        units=str(item.get("units")) if item.get("units") is not None else None,
        sigma=str(item.get("sigma")) if item.get("sigma") is not None else None,
        reference=str(item.get("ref")) if item.get("ref") is not None else None,
        description=str(item.get("desc")) if item.get("desc") is not None else None,
    )


def generated_timestamp() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)
