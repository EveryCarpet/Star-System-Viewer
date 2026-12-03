from __future__ import annotations

from datetime import datetime, timezone
from math import cos, radians, sin

from ..models import (
    AsteroidBeltLayerResponse,
    AsteroidBeltParticle,
    DataQualityBadge,
    SourceRecord,
    SourceTier,
    Vector3Kilometers,
)

# IAU 2012 Resolution B2 conventional astronomical unit.
ASTRONOMICAL_UNIT_KM = 149_597_870.7

# First-pass visual bounds for the main asteroid belt. These are not ephemerides;
# they are a sourced region guide for the main belt between Mars and Jupiter.
MAIN_BELT_INNER_RADIUS_AU = 2.1
MAIN_BELT_OUTER_RADIUS_AU = 3.3
MAIN_BELT_REFERENCE_FRAME = "Heliocentric ecliptic J2000 visual guide; positions are derived display samples in km"


def asteroid_belt_source_record() -> SourceRecord:
    return SourceRecord(
        source_id="derived-main-asteroid-belt-guide",
        name="Derived main asteroid belt visual guide",
        provider="Sol System Viewer derived layer from NASA/JPL public descriptions",
        provider_url="https://science.nasa.gov/solar-system/asteroids-comets-meteors/",
        license_name="Derived visualization; no individual asteroid observations encoded",
        tier=SourceTier.derived,
        badge_label="Derived belt guide",
        notes=(
            "A non-ephemeris annular guide for the main asteroid belt region between Mars and Jupiter. "
            "It uses deterministic display particles only; named asteroids such as Ceres, Pallas, Vesta, "
            "and Eros remain separate JPL Horizons state-vector objects."
        ),
    )


def build_asteroid_belt_layer(sample_count: int = 720) -> AsteroidBeltLayerResponse:
    source = asteroid_belt_source_record()
    particles: list[AsteroidBeltParticle] = []
    bounded_count = max(120, min(sample_count, 2_400))
    span = MAIN_BELT_OUTER_RADIUS_AU - MAIN_BELT_INNER_RADIUS_AU
    golden_angle_deg = 137.50776405003785

    for index in range(bounded_count):
        # Deterministic low-discrepancy scatter avoids implying live asteroid detections.
        longitude_deg = (index * golden_angle_deg) % 360.0
        radial_fraction = ((index * 37) % bounded_count) / max(1, bounded_count - 1)
        radius_au = MAIN_BELT_INNER_RADIUS_AU + span * radial_fraction

        # Lightly de-emphasize broad Kirkwood-gap-like zones without claiming a catalog model.
        gap_factor = min(
            _gap_weight(radius_au, 2.50, 0.025),
            _gap_weight(radius_au, 2.82, 0.030),
            _gap_weight(radius_au, 2.95, 0.030),
        )
        vertical_seed = sin(index * 12.9898) * 43758.5453
        inclination_deg = (vertical_seed - int(vertical_seed)) * 12.0 - 6.0
        radius_km = radius_au * ASTRONOMICAL_UNIT_KM
        longitude = radians(longitude_deg)
        inclination = radians(inclination_deg)
        planar_radius_km = radius_km * cos(inclination)

        particles.append(
            AsteroidBeltParticle(
                particle_id=f"belt-{index:04d}",
                position_km=Vector3Kilometers(
                    x_km=planar_radius_km * cos(longitude),
                    y_km=planar_radius_km * sin(longitude),
                    z_km=radius_km * sin(inclination),
                ),
                radius_au=radius_au,
                longitude_deg=longitude_deg,
                inclination_deg=inclination_deg,
                weight=max(0.12, gap_factor),
            )
        )

    return AsteroidBeltLayerResponse(
        generated_at_utc=datetime.now(timezone.utc),
        source=source,
        data_quality=DataQualityBadge(
            label=source.badge_label,
            tier=source.tier,
            summary=source.notes,
        ),
        reference_frame=MAIN_BELT_REFERENCE_FRAME,
        origin_body="sun",
        inner_radius_au=MAIN_BELT_INNER_RADIUS_AU,
        outer_radius_au=MAIN_BELT_OUTER_RADIUS_AU,
        notes=(
            "This layer is a visual density guide, not a real asteroid catalog. "
            "Use the JPL Horizons small-body objects for actual state vectors."
        ),
        particles=particles,
    )


def _gap_weight(radius_au: float, gap_center_au: float, half_width_au: float) -> float:
    distance = abs(radius_au - gap_center_au)
    if distance >= half_width_au:
        return 1.0
    return 0.22 + 0.78 * (distance / half_width_au)