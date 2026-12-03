from __future__ import annotations

from datetime import datetime, timezone
from dataclasses import asdict
import logging
from math import sqrt

from ..models import (
    AvailableTimeScales,
    DataQualityBadge,
    ObjectType,
    SimulationBodyState,
    SimulationStateResponse,
    SourceRecord,
    SourceTier,
    StateVector,
    Vector3Kilometers,
    Vector3KilometersPerSecond,
    UnavailableTimeScales,
)
from .astronomy_time import (
    AstronomyTimeConverter, EphemerisTimeScales, UTC_JD_CONVENTION, select_astronomy_time_converter,
)
from .ephemeris_provider import BodyState, EphemerisProvider

logger = logging.getLogger(__name__)


class SimulationStateService:
    """Translate provider-neutral snapshots into the stable public API model."""

    def __init__(
        self, provider: EphemerisProvider,
        time_converter: AstronomyTimeConverter | None = None,
    ) -> None:
        self._provider = provider
        self._time_converter = time_converter

    def state_at(self, requested_at_utc: datetime) -> SimulationStateResponse:
        snapshot = self._provider.get_snapshot(requested_at_utc)
        earth_position = snapshot.states.get("earth")
        source = SourceRecord(
            source_id=snapshot.model_id,
            name=snapshot.model_label,
            provider=snapshot.provider_label,
            provider_url=snapshot.source_url,
            license_name=snapshot.source_license,
            tier=SourceTier(snapshot.source_tier),
            badge_label=snapshot.badge_label,
            notes=(
                f"Provider {snapshot.provider_id}; model {snapshot.model_id}; "
                f"{snapshot.origin}; {snapshot.reference_frame}; {snapshot.computational_timescale}."
            ),
        )
        quality = DataQualityBadge(
            label=snapshot.badge_label,
            tier=SourceTier(snapshot.source_tier),
            summary=snapshot.quality_summary,
        )
        objects = [
            self._to_api_body(
                body,
                source=source,
                quality=quality,
                earth_position=earth_position,
            )
            for body in snapshot.states.values()
        ]
        return SimulationStateResponse(
            requested_at_utc=snapshot.requested_utc,
            generated_at_utc=datetime.now(timezone.utc),
            julian_date_utc=snapshot.julian_date_utc,
            time_standard=snapshot.computational_timescale,
            computational_timescale=snapshot.computational_timescale,
            provider_id=snapshot.provider_id,
            model_id=snapshot.model_id,
            precision=snapshot.precision,
            offline=snapshot.offline,
            position_unit=snapshot.position_unit,
            reference_frame=snapshot.reference_frame,
            origin_body=snapshot.origin,
            valid_from_utc=snapshot.valid_from_utc,
            valid_until_utc=snapshot.valid_until_utc,
            objects=objects,
            limitations=list(snapshot.known_limitations),
            julian_date_tt=snapshot.julian_date_tt,
            julian_date_tdb=snapshot.julian_date_tdb,
            fallback_reason=snapshot.fallback_reason,
            kernel=snapshot.kernel,
            fallback_used=snapshot.fallback_reason is not None,
            selection=snapshot.selection,
            time_scales=self._time_metadata(snapshot.requested_utc, snapshot.evaluation_time),
        )

    def _time_metadata(
        self, requested_utc: datetime, converted: EphemerisTimeScales | None = None,
    ) -> AvailableTimeScales | UnavailableTimeScales:
        # Conversion is additive metadata, never an input to the approximate model.
        # Selection/loading/serialization failures must all leave its positions usable.
        try:
            if converted is None:
                converter = (
                    self._time_converter if self._time_converter is not None
                    else select_astronomy_time_converter()
                )
                converted = converter.from_utc(requested_utc)
            return AvailableTimeScales(
                requested_utc=converted.requested_utc,
                julian_dates={
                    scale: asdict(getattr(converted, scale))
                    for scale in ("utc", "tai", "tt", "tdb")
                },
                utc_julian_date_convention=UTC_JD_CONVENTION,
                converter_id=converted.converter_id,
                leap_second_source=converted.leap_second_source,
                offline=converted.offline,
                provisional=converted.provisional,
                warnings=list(converted.warnings),
            )
        except Exception:
            logger.exception("Simulation time-scale metadata conversion failed")
            return UnavailableTimeScales()

    @staticmethod
    def _to_api_body(
        body: BodyState,
        *,
        source: SourceRecord,
        quality: DataQualityBadge,
        earth_position: BodyState | None,
    ) -> SimulationBodyState:
        if body.kernel_target is not None:
            target = body.kernel_target
            source = source.model_copy(update={
                "notes": source.notes + f" Target NAIF {target.target_naif_id}: {target.target_kind}; "
                f"output origin NAIF {target.origin_naif_id}; kernel chain {target.kernel_chain}.",
            })
            quality = quality.model_copy(update={
                "summary": quality.summary + " " + body.target_definition + ". "
                + " ".join(body.known_limitations),
            })
        distance_from_earth = None
        if earth_position is not None:
            distance_from_earth = _distance(body.position_km, earth_position.position_km)
        velocity = None
        if body.velocity_km_s is not None:
            velocity = Vector3KilometersPerSecond(
                x_km_s=body.velocity_km_s[0],
                y_km_s=body.velocity_km_s[1],
                z_km_s=body.velocity_km_s[2],
            )
        return SimulationBodyState(
            object_id=body.body_id,
            name=body.display_name,
            object_type=ObjectType(body.object_type),
            source=source,
            data_quality=quality,
            state_vector=StateVector(
                epoch_utc=body.evaluation_epoch_utc,
                reference_frame=body.reference_frame,
                origin_body=body.origin,
                position_km=Vector3Kilometers(
                    x_km=body.position_km[0],
                    y_km=body.position_km[1],
                    z_km=body.position_km[2],
                ),
                velocity_km_s=velocity,
                distance_from_sun_km=_magnitude(body.position_km),
                distance_from_earth_km=distance_from_earth,
                target_definition=body.target_definition,
                known_limitations=list(body.known_limitations),
                kernel_target=body.kernel_target,
            ),
        )


def _magnitude(vector: tuple[float, float, float]) -> float:
    return sqrt(sum(component * component for component in vector))


def _distance(
    first: tuple[float, float, float],
    second: tuple[float, float, float],
) -> float:
    return _magnitude(tuple(first[index] - second[index] for index in range(3)))
