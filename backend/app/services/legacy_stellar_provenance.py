"""Truthful metadata for six preserved legacy illustrations, including old caches.

This does not validate, propagate or change their numeric positions. Original
catalog rows and retrieval times were never retained; do not manufacture them.
"""
from ..models import CatalogPlacementProvenance, CelestialObject, DataQualityBadge, SourceRecord, SourceTier

SOURCE_ID = "fixed-alpha-centauri-catalog"
SIMBAD = "https://simbad.cds.unistra.fr/simbad/"
ARCHIVE = "https://exoplanetarchive.ipac.caltech.edu/"
RECORDS = {
    "alpha_centauri_system": (
        "system_marker", "Legacy comments cite SIMBAD Alpha Centauri J2000 coordinates and 750.81 mas parallax.",
        "System display marker, not a physical star or a verified barycenter. Its radius is illustrative.", [SIMBAD]),
    "alpha_centauri_a": (
        "star_illustration", "Legacy comments cite SIMBAD * alf Cen A with the shared Alpha Centauri parallax.",
        "Fixed display vector; no binary-orbit propagation or independent component distance.", [SIMBAD]),
    "alpha_centauri_b": (
        "star_illustration", "Legacy comments cite SIMBAD * alf Cen B with the shared Alpha Centauri parallax.",
        "Fixed display vector; no binary-orbit propagation or independent component distance.", [SIMBAD]),
    "proxima_centauri": (
        "star_illustration", "Legacy comments cite SIMBAD NAME Proxima Centauri and Gaia DR3 parallax; no Gaia source ID was retained.",
        "Fixed display vector; no proper-motion or radial-velocity propagation.", [SIMBAD, "https://www.cosmos.esa.int/web/gaia"]),
    "proxima_centauri_b": (
        "planet_offset", "Legacy comments cite NASA Exoplanet Archive pscomppars and a 0.04848 AU orbital size; the row/reference is missing.",
        "Illustrative fixed negative-ecliptic-Z offset from Proxima, not a measured location, orbital phase or current confirmation-status check.", [ARCHIVE]),
    "proxima_centauri_d": (
        "planet_offset", "Legacy comments cite NASA Exoplanet Archive pscomppars and a 0.02881 AU orbital size; the row/reference is missing.",
        "Illustrative fixed positive-ecliptic-Z offset from Proxima, not a measured location, orbital phase or current confirmation-status check.", [ARCHIVE]),
}


def legacy_source_record() -> SourceRecord:
    return SourceRecord(
        source_id=SOURCE_ID, name="Legacy stellar illustrations (unverified source history)",
        provider="SSV legacy placements; historical SIMBAD/Gaia/Exoplanet Archive claims not revalidated",
        provider_url=SIMBAD,
        license_name="Upstream source terms and credits retained; coordinate conversion is not a license",
        tier=SourceTier.lower_precision, badge_label="Legacy placement: epoch unknown",
        notes=("Preserved illustrative positions, not live or precision stellar ephemerides. "
               "Original catalog rows, measurement epochs and retrieval times are unavailable. "
               "J2000 describes the claimed axes, not a verified observation epoch. "
               "The displayed compatibility epoch/last-sync timestamp is a snapshot time, not a new stellar measurement. "
               "No proper motion, annual parallax or orbital phase is calculated. "
               "Alpha Centauri System is a nonphysical marker; Proxima planet positions are illustrative offsets. "
               "Do not use these records for navigation or precision distances."),
    )


def disclose_legacy_placement(obj: CelestialObject) -> CelestialObject:
    entry = RECORDS.get(obj.object_id)
    if entry is None or obj.source.source_id != SOURCE_ID:
        return obj  # Never downgrade a future genuine catalog/provider sharing these IDs.
    kind, claim, method, urls = entry
    source = legacy_source_record()
    provenance = CatalogPlacementProvenance(
        target_kind=kind, method=method, original_source_claim=claim, source_urls=urls,
    )
    return obj.model_copy(update={
        "source": source, "catalog_placement": provenance,
        "data_quality": DataQualityBadge(label=source.badge_label, tier=source.tier,
                                         summary=method + " " + source.notes),
    })
