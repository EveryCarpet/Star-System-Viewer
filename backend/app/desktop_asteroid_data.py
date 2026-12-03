"""Small immutable public reference catalog, never a synchronized science cache."""
import hashlib
from math import isfinite
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from .models import CelestialObject
from .resource_paths import resource_root

ASSET_PATH = "data/asteroid-references-v1.json"
ASSET_SHA256 = "2e8af0b66c9ddb8a661a45108e1526c51e0435307439069873bcc94c8de350fb"


class AsteroidReferences(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: int
    purpose: str
    provenance: dict
    objects: list[CelestialObject]


def load_asteroids(path: Path | None = None, *, expected_sha256=ASSET_SHA256):
    path = path if path is not None else resource_root() / "public/assets" / ASSET_PATH
    with path.open("rb") as stream:
        raw = stream.read(131073)
    if len(raw) > 131072 or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("Bundled asteroid reference failed size/hash verification.")
    data = AsteroidReferences.model_validate_json(raw)
    from .services.horizons_ephemeris import SMALL_BODY_OBJECT_IDS, HORIZONS_REFERENCE_FRAME
    if data.schema_version != 1 or {item.object_id for item in data.objects} != SMALL_BODY_OBJECT_IDS or len(data.objects) != len(SMALL_BODY_OBJECT_IDS):
        raise ValueError("Unsupported asteroid reference membership.")
    for item in data.objects:
        if (not item.reference_only or item.reference_parent is not None
                or item.source.source_id != "ssv-horizons-fixed-asteroid-reference-v1"
                or item.state_vector.reference_frame != HORIZONS_REFERENCE_FRAME
                or item.state_vector.origin_body != "sun" or item.state_vector.units.distance != "kilometer"
                or item.state_vector.epoch_utc.tzinfo is None
                or not all(isfinite(v) for v in item.state_vector.position_km.model_dump().values())):
            raise ValueError("Unsupported asteroid reference metadata.")
    return data
