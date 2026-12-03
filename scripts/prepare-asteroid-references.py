"""Export only allowlisted public Horizons vectors, never a database or private fields."""
import argparse
from contextlib import closing
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.desktop_runtime import local_path
from app.models import CelestialObject, DataQualityBadge, SourceRecord, SourceTier, StateVector, Vector3Kilometers, Vector3KilometersPerSecond
from app.services.horizons_ephemeris import BODY_DEFINITIONS, HORIZONS_REFERENCE_FRAME, SMALL_BODY_OBJECT_IDS


def build_reference(path: Path) -> dict:
    definitions = [body for body in BODY_DEFINITIONS if body.object_id in SMALL_BODY_OBJECT_IDS]
    objects = []
    # Explicit columns and identifiers. No free-form source notes, names, owner
    # fields, annotations, unrelated records or private database path are exported.
    query = """SELECT v.epoch_utc,v.reference_frame,v.origin_body,
        v.position_x_km,v.position_y_km,v.position_z_km,
        v.velocity_x_km_s,v.velocity_y_km_s,v.velocity_z_km_s,
        v.distance_from_sun_km,v.distance_from_earth_km
        FROM state_vectors v JOIN object_records o USING(object_id)
        WHERE v.object_id=? AND o.source_id='jpl-horizons-vectors'"""
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as connection:
        connection.execute("PRAGMA query_only=ON")
        for body in definitions:
            row = connection.execute(query, (body.object_id,)).fetchone()
            if row is None:
                raise ValueError(f"Missing verified public Horizons vector for {body.object_id}.")
            epoch, frame, origin, *values = row
            if frame != HORIZONS_REFERENCE_FRAME or origin != "sun" or not all(
                    value is None or math.isfinite(value) for value in values):
                raise ValueError("Unsupported public vector frame/origin or non-finite data.")
            note = (
                "Bundled JPL Horizons fixed-epoch asteroid reference, NOT a current position or orbital propagation. "
                "Scientific vector epoch is preserved; the simulation clock does not update this object. "
                "No remote sync has occurred in this desktop profile. The compatibility last_synced_at_utc "
                "field holds the reference epoch, not a new ingestion or retrieval time."
            )
            source = SourceRecord(source_id="ssv-horizons-fixed-asteroid-reference-v1",
                name="JPL Horizons asteroid reference (not current)", provider="NASA/JPL Solar System Dynamics",
                provider_url="https://ssd.jpl.nasa.gov/api/horizons.api",
                license_name="NASA/JPL SSD public-domain data; citation and no endorsement; not SSV's code license",
                tier=SourceTier.derived, badge_label="Asteroid reference - not current", notes=note)
            vector = StateVector(epoch_utc=datetime.fromisoformat(epoch), reference_frame=frame, origin_body=origin,
                position_km=Vector3Kilometers(x_km=values[0], y_km=values[1], z_km=values[2]),
                velocity_km_s=None if any(value is None for value in values[3:6]) else
                    Vector3KilometersPerSecond(x_km_s=values[3], y_km_s=values[4], z_km_s=values[5]),
                distance_from_sun_km=values[6], distance_from_earth_km=values[7],
                target_definition=f"JPL Horizons small-body command {body.horizons_command}; fixed reference epoch",
                known_limitations=[note])
            objects.append(CelestialObject(object_id=body.object_id, slug=body.slug, name=body.name,
                object_type=body.object_type, radius_km=body.radius_km, display_color_hex=body.display_color_hex,
                sort_order=body.sort_order, source=source,
                data_quality=DataQualityBadge(label=source.badge_label,tier=source.tier,summary=note),
                state_vector=vector, last_synced_at_utc=vector.epoch_utc, reference_only=True).model_dump(mode="json"))
    return {"schema_version":1, "purpose":"Public fixed-epoch asteroid references, not a current ephemeris",
        "provenance":{"source_url":"https://ssd.jpl.nasa.gov/horizons/",
            "reuse_guidance":"https://ssd.jpl.nasa.gov/faq.html",
            "source_updated_at_utc":None, "original_retrieval_at_utc":None,
            "preparation_script":"scripts/prepare-asteroid-references.py",
            "extraction":"Allowlisted numeric public state-vector columns only; no owner database is distributed.",
            "credit":"NASA/JPL Solar System Dynamics, Horizons vectors at the listed reference epochs; SSV reference packaging."},
        "objects":objects}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source, output = local_path(args.source_cache), local_path(args.output)
    if not source.is_relative_to(ROOT) or not output.is_relative_to(ROOT):
        parser.error("Inputs/outputs must stay inside SSV.")
    if output.exists():
        parser.error("Choose a NEW output file; existing assets are preserved.")
    raw = (json.dumps(build_reference(source), indent=2, allow_nan=False) + "\n").encode()
    if len(raw) > 131072:
        raise ValueError("Asteroid reference exceeded 128 KiB.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as stream:
        stream.write(raw)
    print(json.dumps({"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()},indent=2))


if __name__ == "__main__":
    main()
