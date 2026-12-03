"""A tiny public fixed-epoch Moon reference; no runtime kernel or remote requests."""
from __future__ import annotations

import hashlib
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from .models import CelestialObject
from .resource_paths import resource_root

ASSET_PATH = "data/moon-reference-v1.json"
# Filled only after the reproducible preparation script has generated the asset.
ASSET_SHA256 = "1988c5191e149aa385a6eee24023036d4c128753f5b4a8283ed38c9670e6a2d2"
SOURCE_ID = "ssv-de440s-fixed-moon-reference-v1"


class ReferenceData(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: int
    purpose: str
    provenance: dict
    moon: CelestialObject


def load_reference(path: Path | None = None, *, expected_sha256: str = ASSET_SHA256) -> ReferenceData:
    path = path if path is not None else resource_root() / "public/assets" / ASSET_PATH
    with path.open("rb") as stream:
        raw = stream.read(32769)
    if len(raw) > 32768 or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("Bundled lunar reference failed size/hash verification.")
    data = ReferenceData.model_validate_json(raw)
    moon = data.moon
    if (data.schema_version != 1 or moon.object_id != "moon" or moon.object_type.value != "moon"
            or moon.source.source_id != SOURCE_ID or moon.reference_parent is None
            or moon.reference_parent.object_id != "earth"
            or moon.state_vector.kernel_target is None
            or moon.state_vector.kernel_target.target_naif_id != 301
            or moon.state_vector.kernel_target.target_kind != "physical_center"):
        raise ValueError("Unsupported bundled lunar reference identity.")
    parent = moon.reference_parent.state_vector
    if parent.kernel_target is None or parent.kernel_target.target_naif_id != 399 or parent.kernel_target.target_kind != "physical_center":
        raise ValueError("Lunar reference requires Earth physical center, not its barycenter.")
    tdb = data.provenance.get("evaluation_tdb")
    if (data.provenance.get("model_id") != "DE440s"
            or data.provenance.get("reference_frame") != moon.state_vector.reference_frame
            or data.provenance.get("origin") != moon.state_vector.origin_body
            or data.provenance.get("position_unit") != "kilometer"
            or not isinstance(tdb, dict) or tdb.get("scale") != "tdb"):
        raise ValueError("Lunar reference provenance does not identify the scientific frame/units/timescale.")
    return data

