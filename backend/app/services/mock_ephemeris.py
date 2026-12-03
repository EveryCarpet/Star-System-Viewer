from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from math import sqrt

from ..models import CelestialObject, DataQualityBadge, ObjectType, SourceRecord, SourceTier, StateVector, Vector3Kilometers, Vector3KilometersPerSecond

# IAU 2012 Resolution B2 conventional astronomical unit.
ASTRONOMICAL_UNIT_KM = 149_597_870.7
MOCK_REFERENCE_FRAME = "Heliocentric mean ecliptic and equinox of J2000 (mock Milestone 1)"
MOCK_EPOCH_UTC = datetime(2026, 6, 14, 12, 0, 0, tzinfo=timezone.utc)


@dataclass(frozen=True)
class MockBodySeed:
    object_id: str
    slug: str
    name: str
    object_type: ObjectType
    radius_km: float
    display_color_hex: str
    sort_order: int
    position_km: tuple[float, float, float]
    velocity_km_s: tuple[float, float, float]


class MockEphemerisProvider:
    def fetch_objects(self) -> list[CelestialObject]:
        source = SourceRecord(
            source_id="mock-heliocentric-state-vectors",
            name="Milestone 1 Mock Ephemeris",
            provider="Sol System Viewer backend",
            provider_url="https://ssd.jpl.nasa.gov/horizons/",
            license_name="Internal development seed data",
            tier=SourceTier.mock,
            badge_label="Mock / Milestone 1",
            notes=(
                "Synthetic heliocentric state vectors used to validate the API and viewer wiring. "
                "Replace with JPL Horizons-derived vectors in Milestone 2."
            ),
        )

        seeds = self._build_seed_data()
        earth_seed = next(seed for seed in seeds if seed.object_id == "earth")
        earth_position = earth_seed.position_km
        last_synced_at_utc = datetime.now(timezone.utc)
        objects: list[CelestialObject] = []

        for seed in seeds:
            distance_from_sun_km = _vector_magnitude(seed.position_km)
            distance_from_earth_km = _vector_magnitude(_subtract_vectors(seed.position_km, earth_position))
            if seed.object_id == "earth":
                distance_from_earth_km = 0.0

            objects.append(
                CelestialObject(
                    object_id=seed.object_id,
                    slug=seed.slug,
                    name=seed.name,
                    object_type=seed.object_type,
                    radius_km=seed.radius_km,
                    display_color_hex=seed.display_color_hex,
                    source=source,
                    data_quality=DataQualityBadge(
                        label=source.badge_label,
                        tier=source.tier,
                        summary=source.notes,
                    ),
                    state_vector=StateVector(
                        epoch_utc=MOCK_EPOCH_UTC,
                        reference_frame=MOCK_REFERENCE_FRAME,
                        origin_body="sun",
                        position_km=Vector3Kilometers(
                            x_km=seed.position_km[0],
                            y_km=seed.position_km[1],
                            z_km=seed.position_km[2],
                        ),
                        velocity_km_s=Vector3KilometersPerSecond(
                            x_km_s=seed.velocity_km_s[0],
                            y_km_s=seed.velocity_km_s[1],
                            z_km_s=seed.velocity_km_s[2],
                        ),
                        distance_from_sun_km=distance_from_sun_km,
                        distance_from_earth_km=distance_from_earth_km,
                    ),
                    last_synced_at_utc=last_synced_at_utc,
                    sort_order=seed.sort_order,
                )
            )

        return objects

    def _build_seed_data(self) -> list[MockBodySeed]:
        return [
            MockBodySeed(
                object_id="sun",
                slug="sun",
                name="Sun",
                object_type=ObjectType.star,
                radius_km=696_340,
                display_color_hex="#f6c65b",
                sort_order=0,
                position_km=(0.0, 0.0, 0.0),
                velocity_km_s=(0.0, 0.0, 0.0),
            ),
            MockBodySeed(
                object_id="mercury",
                slug="mercury",
                name="Mercury",
                object_type=ObjectType.planet,
                radius_km=2_439.7,
                display_color_hex="#c8b9a6",
                sort_order=1,
                position_km=(18_700_000.0, -57_100_000.0, -5_100_000.0),
                velocity_km_s=(44.1, 15.4, -2.1),
            ),
            MockBodySeed(
                object_id="venus",
                slug="venus",
                name="Venus",
                object_type=ObjectType.planet,
                radius_km=6_051.8,
                display_color_hex="#e8c27f",
                sort_order=2,
                position_km=(-106_800_000.0, 18_400_000.0, 6_000_000.0),
                velocity_km_s=(-5.9, -34.4, -0.1),
            ),
            MockBodySeed(
                object_id="earth",
                slug="earth",
                name="Earth",
                object_type=ObjectType.planet,
                radius_km=6_371.0,
                display_color_hex="#4d9fff",
                sort_order=3,
                position_km=(-26_400_000.0, 144_200_000.0, 600.0),
                velocity_km_s=(-29.2, -5.4, 0.0),
            ),
            MockBodySeed(
                object_id="moon",
                slug="moon",
                name="Moon",
                object_type=ObjectType.moon,
                radius_km=1_737.4,
                display_color_hex="#d5d7dd",
                sort_order=4,
                position_km=(-26_040_000.0, 144_478_000.0, 2_800.0),
                velocity_km_s=(-28.9, -4.6, 0.1),
            ),
            MockBodySeed(
                object_id="mars",
                slug="mars",
                name="Mars",
                object_type=ObjectType.planet,
                radius_km=3_389.5,
                display_color_hex="#d46b45",
                sort_order=5,
                position_km=(206_000_000.0, 80_400_000.0, -3_600_000.0),
                velocity_km_s=(-8.8, 22.9, 0.7),
            ),
        ]


def _subtract_vectors(left: tuple[float, float, float], right: tuple[float, float, float]) -> tuple[float, float, float]:
    return (left[0] - right[0], left[1] - right[1], left[2] - right[2])


def _vector_magnitude(vector: tuple[float, float, float]) -> float:
    return sqrt(vector[0] ** 2 + vector[1] ** 2 + vector[2] ** 2)
