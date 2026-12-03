"""Reproduce a fixed lunar reference from the existing verified local DE440s file.

No downloads, database access or provider-selection changes. The output is NOT a
kernel, a live ephemeris service, or a current-Moon position claim.
"""
from dataclasses import asdict
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.desktop_reference_data import SOURCE_ID
from app.models import CelestialObject, DataQualityBadge, ReferenceParent, SourceRecord, SourceTier
from app.services.astronomy_time import JulianDateParts, utc_from_tdb_parts
from app.services.composition_catalog import composition_for_object
from app.services.horizons_ephemeris import BODY_DEFINITIONS
from app.services.simulation_state_service import SimulationStateService
from app.services.validated_de440_ephemeris_provider import DE440S_SHA256, ValidatedDe440EphemerisProvider
from app.windows_release_notices import inside


def build_reference(kernel_path: Path) -> dict:
    # This epoch is independently covered by the already-captured Horizons fixture.
    epoch = utc_from_tdb_parts(JulianDateParts(2460676.5, 0.0, "tdb"))
    provider = ValidatedDe440EphemerisProvider(inside(ROOT, kernel_path))
    try:
        snapshot = provider.get_snapshot(epoch)
        bodies = {body.object_id: body for body in SimulationStateService(provider).state_at(epoch).objects}
    finally:
        provider.close()
    moon, earth = bodies["moon"], bodies["earth"]
    definition = next(body for body in BODY_DEFINITIONS if body.object_id == "moon")
    note = (
        "Bundled fixed-epoch reference for lunar surface exploration, NOT the current Moon position. "
        "The Moon and physical Earth-center anchor share the listed epoch and ECLIPJ2000 frame. "
        "Only display placement follows the approximate Earth/Earth-Moon-barycenter marker using this fixed offset; "
        "that translation is not a new scientific state, orbital propagation or current lunar phase. "
        "No remote sync has occurred. The legacy last_synced_at_utc field holds the reference epoch only, "
        "not retrieval or ingestion time. Importing an existing science cache takes precedence."
    )
    source = SourceRecord(
        source_id=SOURCE_ID, name="JPL DE440s fixed lunar reference (not current)",
        provider="NASA/JPL Development Ephemeris; SSV reference preparation",
        provider_url=snapshot.source_url,
        license_name="NASA/JPL numerical data; NAIF use/redistribution rules and attribution; not SSV's code license",
        tier=SourceTier.derived, badge_label="Reference snapshot - not current", notes=note,
    )
    obj = CelestialObject(
        object_id="moon", slug=definition.slug, name="Moon", object_type=definition.object_type,
        radius_km=definition.radius_km, display_color_hex=definition.display_color_hex,
        sort_order=definition.sort_order, source=source,
        data_quality=DataQualityBadge(label=source.badge_label, tier=SourceTier.derived, summary=note),
        composition=composition_for_object("moon", "moon"),
        state_vector=moon.state_vector.model_copy(update={
            "known_limitations": [note, *moon.state_vector.known_limitations]}),
        reference_parent=ReferenceParent(object_id="earth", state_vector=earth.state_vector),
        last_synced_at_utc=epoch,
    )
    return {
        "schema_version": 1,
        "purpose": "Fixed-epoch lunar surface reference, not a current ephemeris or a synchronized cache.",
        "provenance": {
            "provider_id": snapshot.provider_id, "model_id": snapshot.model_id,
            "kernel_file": "de440s.bsp", "kernel_sha256": DE440S_SHA256,
            "kernel_source_url": snapshot.source_url, "kernel_retrieved_at_utc": None,
            "epoch_utc": epoch.isoformat(), "evaluation_tdb": asdict(snapshot.kernel.evaluation_tdb),
            "computational_timescale": snapshot.computational_timescale,
            "reference_frame": snapshot.reference_frame, "origin": snapshot.origin,
            "position_unit": snapshot.position_unit, "velocity_unit": "kilometer per second",
            "preparation_script": "scripts/prepare-desktop-reference.py",
            "credit": "NASA/JPL Solar System Dynamics DE440; NAIF kernel distribution; Park et al. (2021), doi:10.3847/1538-3881/abd414",
            "use_rules": "https://naif.jpl.nasa.gov/naif/rules.html",
            "credit_guidance": "https://naif.jpl.nasa.gov/naif/credit.html",
            "source_scope": "Derived numerical JSON, not a modified SPK or a copy of the SPICE Toolkit.",
            "limitations": list(snapshot.known_limitations),
        },
        "moon": obj.model_dump(mode="json", exclude={"reference_only"}),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", type=Path, default=ROOT / "backend/data/ephemeris/de440s.bsp")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.absolute()
    if ".." in output.parts or not output.is_relative_to(ROOT):
        parser.error("Output must stay inside SSV.")
    if output.exists():
        parser.error("Preserve existing data; choose a new output file.")
    output.parent.mkdir(parents=True, exist_ok=True)
    inside(ROOT, output.parent)
    raw = (json.dumps(build_reference(args.kernel.absolute()), indent=2, allow_nan=False) + "\n").encode()
    if len(raw) > 32768:
        raise ValueError("Reference data exceeded the runtime size budget.")
    with output.open("xb") as stream:
        stream.write(raw)
    print(json.dumps({"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}, indent=2))


if __name__ == "__main__":
    main()

