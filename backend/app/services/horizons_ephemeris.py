from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from io import StringIO
from math import isfinite, sqrt

from .jpl_api_client import JplJsonClient
from .legacy_stellar_provenance import disclose_legacy_placement, legacy_source_record

from ..simulation_time import ensure_utc
from ..models import (
    CelestialObject,
    DataQualityBadge,
    ObjectType,
    OrbitTrail,
    OrbitTrailPoint,
    SourceRecord,
    SourceTier,
    StateVector,
    Vector3Kilometers,
    Vector3KilometersPerSecond,
)

HORIZONS_API_URL = "https://ssd.jpl.nasa.gov/api/horizons.api"
HORIZONS_REFERENCE_FRAME = "Heliocentric ecliptic J2000 state vectors, ICRF, geometric, km and km/s"
HORIZONS_CENTER = "500@10"
# IAU 2012 Resolution B2 defines the astronomical unit exactly as 149,597,870,700 meters.
ASTRONOMICAL_UNIT_KM = 149_597_870.7


@dataclass(frozen=True)
class HorizonsBodyDefinition:
    object_id: str
    slug: str
    name: str
    object_type: ObjectType
    horizons_command: str | None
    radius_km: float | None
    display_color_hex: str
    sort_order: int
    trail_days: int


@dataclass(frozen=True)
class FixedCatalogObjectDefinition:
    object_id: str
    slug: str
    name: str
    object_type: ObjectType
    position_km: tuple[float, float, float]
    radius_km: float | None
    display_color_hex: str
    sort_order: int
    notes: str


# Radii are mean radii from NASA/NSSDC planetary fact sheets where available;
# heliocentric state vectors are still fetched from JPL Horizons.
BODY_DEFINITIONS: tuple[HorizonsBodyDefinition, ...] = (
    HorizonsBodyDefinition("sun", "sun", "Sun", ObjectType.star, None, 696_340.0, "#f6c65b", 0, 0),
    HorizonsBodyDefinition("mercury", "mercury", "Mercury", ObjectType.planet, "199", 2_439.7, "#c8b9a6", 1, 120),
    HorizonsBodyDefinition("venus", "venus", "Venus", ObjectType.planet, "299", 6_051.8, "#e8c27f", 2, 255),
    HorizonsBodyDefinition("earth", "earth", "Earth", ObjectType.planet, "399", 6_371.0, "#4d9fff", 3, 370),
    HorizonsBodyDefinition("moon", "moon", "Moon", ObjectType.moon, "301", 1_737.4, "#d5d7dd", 4, 32),
    HorizonsBodyDefinition("mars", "mars", "Mars", ObjectType.planet, "499", 3_389.5, "#d46b45", 5, 700),
    HorizonsBodyDefinition("phobos", "phobos", "Phobos", ObjectType.moon, "401", 11.1, "#9d8a78", 6, 4),
    HorizonsBodyDefinition("deimos", "deimos", "Deimos", ObjectType.moon, "402", 6.2, "#a99784", 7, 5),
    HorizonsBodyDefinition("jupiter", "jupiter", "Jupiter", ObjectType.planet, "599", 69_911.0, "#d9a066", 10, 4335),
    HorizonsBodyDefinition("io", "io", "Io", ObjectType.moon, "501", 1_821.6, "#f0c65a", 11, 8),
    HorizonsBodyDefinition("europa", "europa", "Europa", ObjectType.moon, "502", 1_560.8, "#d8cfc0", 12, 10),
    HorizonsBodyDefinition("ganymede", "ganymede", "Ganymede", ObjectType.moon, "503", 2_634.1, "#b7a184", 13, 15),
    HorizonsBodyDefinition("callisto", "callisto", "Callisto", ObjectType.moon, "504", 2_410.3, "#8b7a68", 14, 20),
    HorizonsBodyDefinition("saturn", "saturn", "Saturn", ObjectType.planet, "699", 58_232.0, "#d7c083", 20, 10760),
    HorizonsBodyDefinition("mimas", "mimas", "Mimas", ObjectType.moon, "601", 198.2, "#c8c2b7", 21, 2),
    HorizonsBodyDefinition("enceladus", "enceladus", "Enceladus", ObjectType.moon, "602", 252.1, "#ecf1f2", 22, 4),
    HorizonsBodyDefinition("tethys", "tethys", "Tethys", ObjectType.moon, "603", 531.1, "#d9d6cf", 23, 5),
    HorizonsBodyDefinition("dione", "dione", "Dione", ObjectType.moon, "604", 561.4, "#cbc6bd", 24, 6),
    HorizonsBodyDefinition("rhea", "rhea", "Rhea", ObjectType.moon, "605", 763.8, "#bbb7ad", 25, 10),
    HorizonsBodyDefinition("titan", "titan", "Titan", ObjectType.moon, "606", 2_574.7, "#d7a85c", 26, 18),
    HorizonsBodyDefinition("hyperion", "hyperion", "Hyperion", ObjectType.moon, "607", 135.0, "#a79073", 27, 22),
    HorizonsBodyDefinition("iapetus", "iapetus", "Iapetus", ObjectType.moon, "608", 734.5, "#b9aa94", 28, 80),
    HorizonsBodyDefinition("uranus", "uranus", "Uranus", ObjectType.planet, "799", 25_362.0, "#9fe3e8", 30, 30685),
    HorizonsBodyDefinition("ariel", "ariel", "Ariel", ObjectType.moon, "701", 578.9, "#d5d9d8", 31, 5),
    HorizonsBodyDefinition("umbriel", "umbriel", "Umbriel", ObjectType.moon, "702", 584.7, "#9d9a93", 32, 8),
    HorizonsBodyDefinition("titania", "titania", "Titania", ObjectType.moon, "703", 788.9, "#c4bbb0", 33, 13),
    HorizonsBodyDefinition("oberon", "oberon", "Oberon", ObjectType.moon, "704", 761.4, "#b1a498", 34, 14),
    HorizonsBodyDefinition("miranda", "miranda", "Miranda", ObjectType.moon, "705", 235.8, "#c6c4bd", 35, 3),
    HorizonsBodyDefinition("neptune", "neptune", "Neptune", ObjectType.planet, "899", 24_622.0, "#4f75ff", 40, 60190),
    HorizonsBodyDefinition("triton", "triton", "Triton", ObjectType.moon, "801", 1_353.4, "#d6c9bf", 41, 12),
    HorizonsBodyDefinition("nereid", "nereid", "Nereid", ObjectType.moon, "802", 170.0, "#a99b90", 42, 720),
    HorizonsBodyDefinition("ceres", "ceres", "Ceres", ObjectType.dwarf_planet, "1;", None, "#b6a27a", 100, 1700),
    HorizonsBodyDefinition("pallas", "pallas", "Pallas", ObjectType.small_body, "2;", None, "#9fa7bb", 101, 1700),
    HorizonsBodyDefinition("juno", "juno", "Juno", ObjectType.small_body, "3;", None, "#b7a78c", 102, 1600),
    HorizonsBodyDefinition("vesta", "vesta", "Vesta", ObjectType.small_body, "4;", None, "#d7c6a1", 103, 1400),
    HorizonsBodyDefinition("hygiea", "hygiea", "Hygiea", ObjectType.small_body, "10;", None, "#8f8d86", 104, 2050),
    HorizonsBodyDefinition("psyche", "psyche", "Psyche", ObjectType.small_body, "16;", None, "#c59d7e", 105, 1825),
    HorizonsBodyDefinition("lutetia", "lutetia", "Lutetia", ObjectType.small_body, "21;", None, "#a99782", 106, 1400),
    HorizonsBodyDefinition("ida", "ida", "Ida", ObjectType.small_body, "243;", None, "#a98467", 107, 1760),
    HorizonsBodyDefinition("mathilde", "mathilde", "Mathilde", ObjectType.small_body, "253;", None, "#827b72", 108, 1580),
    HorizonsBodyDefinition("davida", "davida", "Davida", ObjectType.small_body, "511;", None, "#7d7468", 109, 2100),
    HorizonsBodyDefinition("interamnia", "interamnia", "Interamnia", ObjectType.small_body, "704;", None, "#8c8173", 110, 1950),
    HorizonsBodyDefinition("gaspra", "gaspra", "Gaspra", ObjectType.small_body, "951;", None, "#ad8361", 111, 1400),
    HorizonsBodyDefinition("itokawa", "itokawa", "Itokawa", ObjectType.small_body, "25143;", None, "#b79875", 112, 560),
    HorizonsBodyDefinition("didymos", "didymos", "Didymos", ObjectType.small_body, "65803;", None, "#c28f68", 113, 780),
    HorizonsBodyDefinition("apophis", "apophis", "Apophis", ObjectType.small_body, "99942;", None, "#d3996e", 114, 420),
    HorizonsBodyDefinition("bennu", "bennu", "Bennu", ObjectType.small_body, "101955;", None, "#776e64", 115, 440),
    HorizonsBodyDefinition("ryugu", "ryugu", "Ryugu", ObjectType.small_body, "162173;", None, "#756b60", 116, 520),
    HorizonsBodyDefinition("eros", "eros", "Eros", ObjectType.small_body, "433;", None, "#d09265", 117, 700),
    HorizonsBodyDefinition("voyager_1", "voyager-1", "Voyager 1", ObjectType.spacecraft, "-31", None, "#f6d56f", 200, 3650),
    HorizonsBodyDefinition("voyager_2", "voyager-2", "Voyager 2", ObjectType.spacecraft, "-32", None, "#dfca73", 201, 3650),
    HorizonsBodyDefinition("pioneer_10", "pioneer-10", "Pioneer 10", ObjectType.spacecraft, "-23", None, "#dca96c", 202, 3650),
    HorizonsBodyDefinition("pioneer_11", "pioneer-11", "Pioneer 11", ObjectType.spacecraft, "-24", None, "#c99768", 203, 3650),
    HorizonsBodyDefinition("new_horizons", "new-horizons", "New Horizons", ObjectType.spacecraft, "-98", None, "#74d5e8", 204, 3650),
)

SMALL_BODY_OBJECT_IDS = {body.object_id for body in BODY_DEFINITIONS if body.object_type in {ObjectType.dwarf_planet, ObjectType.small_body}}

# Legacy display placements: source comments claimed derivation from SIMBAD J2000
# coordinates (14h39m36.50s, -60d50m02.3s) and 750.81 mas parallax,
# then rotated from equatorial coordinates into the app's heliocentric ecliptic frame.
# The component stars use the same system parallax to preserve their observed angular separation.
# Proxima b/d are fixed first-pass offsets from Proxima using NASA Exoplanet Archive semi-major axes;
# Original catalog rows/epochs were not retained. These are unverified illustrations,
# not a verified barycenter or current orbital phase ephemerides; metadata discloses this.
FIXED_CATALOG_OBJECTS: tuple[FixedCatalogObjectDefinition, ...] = (
    FixedCatalogObjectDefinition(
        object_id="alpha_centauri_system",
        slug="alpha-centauri-system",
        name="Alpha Centauri System",
        object_type=ObjectType.star,
        position_km=(-15_364_909_119_017.596, -26_062_931_711_877.07, -27_815_234_625_820.37),
        radius_km=1_000_000.0,
        display_color_hex="#ffdca8",
        sort_order=10_000,
        notes="Static catalog-derived Alpha Centauri AB system reference point; not a live stellar ephemeris object.",
    ),
    FixedCatalogObjectDefinition(
        object_id="alpha_centauri_a",
        slug="alpha-centauri-a",
        name="Alpha Centauri A",
        object_type=ObjectType.star,
        position_km=(-15_364_904_888_122.557, -26_062_920_860_784.254, -27_815_247_130_423.242),
        radius_km=None,
        display_color_hex="#fff2c4",
        sort_order=10_010,
        notes="SIMBAD * alf Cen A catalog coordinate projected with the Alpha Centauri system parallax.",
    ),
    FixedCatalogObjectDefinition(
        object_id="alpha_centauri_b",
        slug="alpha-centauri-b",
        name="Alpha Centauri B",
        object_type=ObjectType.star,
        position_km=(-15_364_543_055_288.754, -26_060_642_462_600.14, -27_817_581_672_060.832),
        radius_km=None,
        display_color_hex="#ffd08a",
        sort_order=10_020,
        notes="SIMBAD * alf Cen B catalog coordinate projected with the Alpha Centauri system parallax.",
    ),
    FixedCatalogObjectDefinition(
        object_id="proxima_centauri",
        slug="proxima-centauri",
        name="Proxima Centauri",
        object_type=ObjectType.star,
        position_km=(-14_642_430_804_937.23, -24_479_915_974_966.258, -28_290_150_443_952.945),
        radius_km=None,
        display_color_hex="#ff8f72",
        sort_order=10_100,
        notes="SIMBAD NAME Proxima Centauri catalog coordinate and Gaia DR3 parallax.",
    ),
    FixedCatalogObjectDefinition(
        object_id="proxima_centauri_d",
        slug="proxima-centauri-d",
        name="Proxima Centauri d",
        object_type=ObjectType.planet,
        position_km=(-14_642_430_804_937.23, -24_479_915_974_966.258, -28_290_146_134_038.29),
        radius_km=None,
        display_color_hex="#b58cff",
        sort_order=10_110,
        notes="NASA Exoplanet Archive confirmed planet; fixed offset uses 0.02881 AU semi-major axis.",
    ),
    FixedCatalogObjectDefinition(
        object_id="proxima_centauri_b",
        slug="proxima-centauri-b",
        name="Proxima Centauri b",
        object_type=ObjectType.planet,
        position_km=(-14_642_430_804_937.23, -24_479_915_974_966.258, -28_290_157_696_457.72),
        radius_km=None,
        display_color_hex="#67c7ff",
        sort_order=10_120,
        notes="NASA Exoplanet Archive confirmed planet; fixed offset uses 0.04848 AU semi-major axis.",
    ),
)


class JplHorizonsEphemerisProvider:
    def __init__(self, client: JplJsonClient):
        self.client = client

    def fetch_objects(self) -> list[CelestialObject]:
        epoch_utc = datetime.now(timezone.utc).replace(microsecond=0)
        source = horizons_source_record()

        earth_position: tuple[float, float, float] | None = None
        vectors: dict[str, HorizonsVector] = {}

        for body in BODY_DEFINITIONS:
            if body.object_id == "sun":
                vector = HorizonsVector(
                    epoch_utc=epoch_utc,
                    position_km=(0.0, 0.0, 0.0),
                    velocity_km_s=(0.0, 0.0, 0.0),
                )
            else:
                if body.horizons_command is None:
                    raise ValueError(f"Missing Horizons command for {body.name}.")
                vector = self._fetch_vector(body.horizons_command, epoch_utc)
            vectors[body.object_id] = vector
            if body.object_id == "earth":
                earth_position = vector.position_km

        if earth_position is None:
            raise ValueError("Earth vector was not returned; Earth-relative distances cannot be computed.")

        last_synced_at_utc = datetime.now(timezone.utc).replace(microsecond=0)
        objects: list[CelestialObject] = []
        for body in BODY_DEFINITIONS:
            vector = vectors[body.object_id]
            distance_from_sun_km = _vector_magnitude(vector.position_km)
            distance_from_earth_km = _vector_magnitude(_subtract_vectors(vector.position_km, earth_position))
            if body.object_id == "earth":
                distance_from_earth_km = 0.0

            objects.append(
                CelestialObject(
                    object_id=body.object_id,
                    slug=body.slug,
                    name=body.name,
                    object_type=body.object_type,
                    radius_km=body.radius_km,
                    display_color_hex=body.display_color_hex,
                    source=source,
                    data_quality=DataQualityBadge(
                        label=source.badge_label,
                        tier=source.tier,
                        summary=source.notes,
                    ),
                    state_vector=StateVector(
                        epoch_utc=vector.epoch_utc,
                        reference_frame=HORIZONS_REFERENCE_FRAME,
                        origin_body="sun",
                        position_km=Vector3Kilometers(
                            x_km=vector.position_km[0],
                            y_km=vector.position_km[1],
                            z_km=vector.position_km[2],
                        ),
                        velocity_km_s=Vector3KilometersPerSecond(
                            x_km_s=vector.velocity_km_s[0],
                            y_km_s=vector.velocity_km_s[1],
                            z_km_s=vector.velocity_km_s[2],
                        ),
                        distance_from_sun_km=distance_from_sun_km,
                        distance_from_earth_km=distance_from_earth_km,
                    ),
                    last_synced_at_utc=last_synced_at_utc,
                    sort_order=body.sort_order,
                )
            )

        fixed_source = fixed_catalog_source_record()
        for system in FIXED_CATALOG_OBJECTS:
            distance_from_sun_km = _vector_magnitude(system.position_km)
            distance_from_earth_km = _vector_magnitude(_subtract_vectors(system.position_km, earth_position))
            objects.append(
                CelestialObject(
                    object_id=system.object_id,
                    slug=system.slug,
                    name=system.name,
                    object_type=system.object_type,
                    radius_km=system.radius_km,
                    display_color_hex=system.display_color_hex,
                    source=fixed_source,
                    data_quality=DataQualityBadge(
                        label=fixed_source.badge_label,
                        tier=fixed_source.tier,
                        summary=fixed_source.notes,
                    ),
                    state_vector=StateVector(
                        epoch_utc=epoch_utc,
                        reference_frame="Heliocentric ecliptic J2000 fixed catalog position, km",
                        origin_body="sun",
                        position_km=Vector3Kilometers(
                            x_km=system.position_km[0],
                            y_km=system.position_km[1],
                            z_km=system.position_km[2],
                        ),
                        velocity_km_s=None,
                        distance_from_sun_km=distance_from_sun_km,
                        distance_from_earth_km=distance_from_earth_km,
                    ),
                    last_synced_at_utc=last_synced_at_utc,
                    sort_order=system.sort_order,
                )
            )

        return [disclose_legacy_placement(obj) for obj in objects]

    def fetch_orbit_trails(
        self,
        object_ids: set[str] | None = None,
        center_utc: datetime | None = None,
    ) -> list[OrbitTrail]:
        source = horizons_source_record()
        center = ensure_utc(center_utc or datetime.now(timezone.utc))
        trails: list[OrbitTrail] = []

        for body in BODY_DEFINITIONS:
            if body.object_id == "sun" or body.horizons_command is None:
                continue
            if object_ids is not None and body.object_id not in object_ids:
                continue

            half_span = max(15, body.trail_days // 2)
            start = center - timedelta(days=half_span)
            stop = center + timedelta(days=half_span)
            vectors = self._fetch_vectors_between(body.horizons_command, start, stop, _orbit_step_for(body))
            trails.append(
                OrbitTrail(
                    object_id=body.object_id,
                    name=body.name,
                    origin_body="Sun center",
                    reference_frame=HORIZONS_REFERENCE_FRAME,
                    position_unit="kilometer",
                    computational_timescale="UT request epochs supplied to JPL Horizons",
                    provider_id="jpl-horizons-api",
                    model_id="horizons-vector-table-2",
                    precision="authoritative remote ephemeris",
                    offline=False,
                    requested_at_utc=center,
                    window_start_utc=start,
                    window_end_utc=stop,
                    target_definition=(
                        f"JPL Horizons target {body.horizons_command} for {body.name}"
                    ),
                    source=source,
                    data_quality=DataQualityBadge(
                        label=source.badge_label,
                        tier=source.tier,
                        summary=(
                            "Sampled JPL Horizons vector ephemeris trail for a "
                            "supplemental body. This is not a circular animation."
                        ),
                    ),
                    points=[
                        OrbitTrailPoint(
                            epoch_utc=vector.epoch_utc,
                            position_km=Vector3Kilometers(
                                x_km=vector.position_km[0],
                                y_km=vector.position_km[1],
                                z_km=vector.position_km[2],
                            ),
                        )
                        for vector in vectors
                    ],
                    known_limitations=[
                        "This supplemental trajectory is queried remotely from Horizons rather than sampled from the selected local major-body provider.",
                        "The request window is formatted at whole-day precision for the Horizons date-span API.",
                    ],
                )
            )

        return trails

    def _fetch_vector(self, command: str, epoch_utc: datetime) -> "HorizonsVector":
        epoch_utc = ensure_utc(epoch_utc)
        params = _base_horizons_params(command) | {
            "TIME_TYPE": "UT",
            "TIME_DIGITS": "SECONDS",
            "TLIST": f"'{_format_horizons_epoch(epoch_utc)}'",
        }
        def parse_single(payload):
            vectors = _parse_horizons_vectors(payload, epoch_utc, command)
            if len(vectors) != 1 or vectors[0].epoch_utc != epoch_utc.replace(microsecond=0):
                raise ValueError("Horizons single-epoch response does not match the requested UTC.")
            return vectors[0]
        # Never retry with a different epoch/query after a failed TLIST request.
        return self.client.evaluate("horizons", params, parse_single)

    def _fetch_vectors_between(self, command: str, start_utc: datetime, stop_utc: datetime, step_size: str) -> list["HorizonsVector"]:
        params = _base_horizons_params(command) | {
            "TIME_TYPE": "UT",
            "START_TIME": start_utc.strftime("%Y-%b-%d"),
            "STOP_TIME": stop_utc.strftime("%Y-%b-%d"),
            "STEP_SIZE": step_size,
        }
        return self.client.evaluate("horizons", params, lambda payload: _parse_horizons_vectors(payload, start_utc, command))


@dataclass(frozen=True)
class HorizonsVector:
    epoch_utc: datetime
    position_km: tuple[float, float, float]
    velocity_km_s: tuple[float, float, float]

def _orbit_step_for(body: HorizonsBodyDefinition) -> str:
    if body.object_type == ObjectType.spacecraft:
        return "90d"
    if body.object_type == ObjectType.moon:
        return "1d"
    if body.object_id == "mercury":
        return "5d"
    if body.object_id in {"venus", "earth"}:
        return "10d"
    if body.object_id in {"mars", "eros"}:
        return "20d"
    if body.object_id == "jupiter":
        return "60d"
    if body.object_id == "saturn":
        return "120d"
    if body.object_id == "uranus":
        return "365d"
    if body.object_id == "neptune":
        return "730d"
    return "45d"

def horizons_source_record() -> SourceRecord:
    return SourceRecord(
        source_id="jpl-horizons-vectors",
        name="JPL Horizons vector ephemeris",
        provider="NASA/JPL Solar System Dynamics Horizons API",
        provider_url="https://ssd.jpl.nasa.gov/api/horizons.api",
        license_name="NASA/JPL public API output",
        tier=SourceTier.authoritative,
        badge_label="JPL Horizons",
        notes=(
            "Sun-centered geometric state vectors requested from JPL Horizons with EPHEM_TYPE=VECTORS, "
            "CENTER=500@10, REF_PLANE=ECLIPTIC, REF_SYSTEM=ICRF, OUT_UNITS=KM-S, and VEC_TABLE=2."
        ),
    )


def fixed_catalog_source_record() -> SourceRecord:
    return legacy_source_record()


def _base_horizons_params(command: str) -> dict[str, str]:
    return {
        "format": "json",
        "COMMAND": command,
        "OBJ_DATA": "NO",
        "MAKE_EPHEM": "YES",
        "EPHEM_TYPE": "VECTORS",
        "CENTER": HORIZONS_CENTER,
        "REF_PLANE": "ECLIPTIC",
        "REF_SYSTEM": "ICRF",
        "OUT_UNITS": "KM-S",
        "VEC_TABLE": "2",
        "CSV_FORMAT": "YES",
        "VEC_CORR": "NONE",
    }


def _parse_horizons_vectors(payload: dict[str, object], fallback_epoch_utc: datetime, command: str) -> list[HorizonsVector]:
    result = str(payload.get("result", ""))
    if "$$SOE" not in result or "$$EOE" not in result:
        raise ValueError(f"Horizons response for COMMAND={command} did not include a vector table.")

    table = result.split("$$SOE", 1)[1].split("$$EOE", 1)[0]
    rows = [line.strip() for line in table.splitlines() if line.strip()]
    if not rows:
        raise ValueError(f"Horizons vector table for COMMAND={command} was empty.")

    vectors: list[HorizonsVector] = []
    for index, row in enumerate(rows):
        reader = csv.reader(StringIO(row))
        columns = [column.strip() for column in next(reader)]
        if len(columns) < 8:
            raise ValueError(f"Horizons vector row for COMMAND={command} had {len(columns)} columns; expected at least 8.")
        numbers = tuple(float(value) for value in columns[2:8])
        if not all(isfinite(value) for value in numbers):
            raise ValueError("Horizons returned a non-finite state vector.")
        vectors.append(
            HorizonsVector(
                epoch_utc=_parse_horizons_epoch(columns[1], fallback_epoch_utc + timedelta(days=index)),
                position_km=numbers[:3],
                velocity_km_s=numbers[3:],
            )
        )
    return vectors


def _parse_horizons_epoch(value: str, fallback: datetime) -> datetime:
    # The adapter requests UT. Reject unexpected scales/dates instead of silently
    # relabeling TDB as UTC or inventing timestamps from a fallback sequence.
    if "B.C." in value or "TDB" in value or "TT" in value:
        raise ValueError("Horizons returned an unsupported epoch or timescale.")
    clean = value.strip().replace("A.D.", "").replace("UT", "").strip()
    for fmt in ("%Y-%b-%d %H:%M:%S.%f", "%Y-%b-%d %H:%M:%S", "%Y-%b-%d"):
        try:
            parsed = datetime.strptime(clean, fmt)
            return parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    raise ValueError("Horizons returned an unrecognized UT calendar timestamp.")


def _format_horizons_epoch(epoch_utc: datetime) -> str:
    return epoch_utc.strftime("%Y-%b-%d %H:%M:%S")


def _subtract_vectors(left: tuple[float, float, float], right: tuple[float, float, float]) -> tuple[float, float, float]:
    return (left[0] - right[0], left[1] - right[1], left[2] - right[2])


def _vector_magnitude(vector: tuple[float, float, float]) -> float:
    return sqrt(vector[0] ** 2 + vector[1] ** 2 + vector[2] ** 2)



