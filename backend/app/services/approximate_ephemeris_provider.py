from __future__ import annotations

from datetime import datetime
from types import MappingProxyType

from ..astronomy_units import position_au_to_km
from ..simulation_time import MODEL_VALID_FROM_UTC, MODEL_VALID_UNTIL_UTC
from .approximate_planetary_ephemeris import (
    REFERENCE_FRAME,
    SOURCE_URL,
    ApproximatePlanetaryEphemeris,
)
from .ephemeris_provider import BodyState, EphemerisSnapshot

PROVIDER_ID = "nasa-jpl-approximate-offline"
PROVIDER_LABEL = "NASA/JPL approximate planetary positions"
MODEL_ID = "jpl-table-1-mean-elements-1800-2050"
MODEL_LABEL = "JPL Table 1 mean orbital elements (1800-2050)"
PRECISION = "approximate"
COMPUTATIONAL_TIMESCALE = "JD(UTC) used directly; no UTC-to-TDB conversion"
ORIGIN = "Sun center"
POSITION_UNIT = "kilometer"
EARTH_BARYCENTER_LIMITATION = (
    "The viewer-facing 'earth' state is a compatibility alias for the JPL Table 1 "
    "Earth-Moon-barycenter solution, not Earth's geocenter."
)
MODEL_LIMITATIONS = (
    "JPL's Table 1 approximation is intended for 1800-2050 and is less precise than Horizons or a Development Ephemeris.",
    "The model evaluates its formula with JD(UTC), not JDTDB; no high-precision time-scale conversion is performed.",
    EARTH_BARYCENTER_LIMITATION,
    "This adapter does not claim velocity vectors because the source table supplies orbital elements rather than state-vector velocities.",
    "Moon, natural satellites, small bodies, spacecraft, and stellar objects remain cached snapshots at their own stated epochs.",
)


class ApproximateEphemerisProvider:
    """Adapt the existing deterministic JPL Table 1 calculation to the provider contract."""

    def __init__(self, calculator: ApproximatePlanetaryEphemeris | None = None) -> None:
        self._calculator = calculator or ApproximatePlanetaryEphemeris()

    def get_snapshot(self, requested_utc: datetime) -> EphemerisSnapshot:
        calculation = self._calculator.calculate(requested_utc)
        states: dict[str, BodyState] = {
            "sun": BodyState(
                body_id="sun",
                display_name="Sun",
                object_type="star",
                position_km=(0.0, 0.0, 0.0),
                velocity_km_s=None,
                origin=ORIGIN,
                reference_frame=REFERENCE_FRAME,
                evaluation_epoch_utc=calculation.requested_utc,
                computational_timescale=COMPUTATIONAL_TIMESCALE,
                provider_id=PROVIDER_ID,
                model_id=MODEL_ID,
                target_definition="Sun center at the origin of this heliocentric model",
            )
        }

        for position in calculation.positions:
            is_earth_alias = position.solution_id == "earth_moon_barycenter"
            body_id = "earth" if is_earth_alias else position.solution_id
            display_name = "Earth" if is_earth_alias else position.display_name
            limitations = (EARTH_BARYCENTER_LIMITATION,) if is_earth_alias else ()
            target_definition = (
                "Earth-Moon barycenter exposed as 'earth' for current viewer compatibility"
                if is_earth_alias
                else f"{position.display_name} approximate heliocentric orbital solution"
            )
            states[body_id] = BodyState(
                body_id=body_id,
                display_name=display_name,
                object_type="planet",
                position_km=position_au_to_km(position.position_au),
                velocity_km_s=None,
                origin=ORIGIN,
                reference_frame=REFERENCE_FRAME,
                evaluation_epoch_utc=calculation.requested_utc,
                computational_timescale=COMPUTATIONAL_TIMESCALE,
                provider_id=PROVIDER_ID,
                model_id=MODEL_ID,
                target_definition=target_definition,
                known_limitations=limitations,
            )

        return EphemerisSnapshot(
            requested_utc=calculation.requested_utc,
            provider_id=PROVIDER_ID,
            provider_label=PROVIDER_LABEL,
            model_id=MODEL_ID,
            model_label=MODEL_LABEL,
            precision=PRECISION,
            computational_timescale=COMPUTATIONAL_TIMESCALE,
            states=MappingProxyType(states),
            origin=ORIGIN,
            reference_frame=REFERENCE_FRAME,
            position_unit=POSITION_UNIT,
            source_url=SOURCE_URL,
            source_license="NASA/JPL public technical data",
            source_tier="derived",
            badge_label="JPL approximate model",
            quality_summary=(
                "Deterministic offline state derived from JPL Table 1 mean orbital elements; "
                "lower precision than Horizons or a Development Ephemeris."
            ),
            offline=True,
            valid_from_utc=MODEL_VALID_FROM_UTC,
            valid_until_utc=MODEL_VALID_UNTIL_UTC,
            julian_date_utc=calculation.julian_date_utc,
            known_limitations=MODEL_LIMITATIONS,
        )
