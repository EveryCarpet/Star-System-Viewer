from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from math import isfinite

from ..models import (
    DataQualityBadge,
    OrbitTrail,
    OrbitTrailPoint,
    SourceRecord,
    SourceTier,
    Vector3Kilometers,
)
from ..simulation_time import ensure_utc
from .ephemeris_provider import (
    BodyState,
    EphemerisProvider,
    EphemerisProviderError,
    EphemerisSnapshot,
)

TRAJECTORY_WINDOW_SOURCE_URL = (
    "https://science.nasa.gov/learn/basics-of-space-flight/chapter1-2/"
)
MOON_PERIOD_SOURCE_URL = "https://science.nasa.gov/moon/moon-phases/"
DEFAULT_SAMPLE_COUNT = 129

@dataclass(frozen=True)
class TrajectoryDefinition:
    body_id: str
    display_name: str
    window_days: float
    origin_object_id: str | None = None
    origin_label: str = "Sun center"

# These rounded windows cover approximately one revolution and affect only how
# much ephemeris is sampled, never how a position is calculated. NASA publishes
# the planetary periods in the linked Basics of Space Flight table and the
# Moon's sidereal revolution as 27.322 days.
MAJOR_TRAJECTORY_DEFINITIONS = (
    TrajectoryDefinition("mercury", "Mercury", 88.0),
    TrajectoryDefinition("venus", "Venus", 225.0),
    TrajectoryDefinition("earth", "Earth", 365.25),
    TrajectoryDefinition(
        "moon",
        "Moon",
        27.322,
        origin_object_id="earth",
        origin_label="Earth geocenter",
    ),
    TrajectoryDefinition("mars", "Mars", 687.0),
    TrajectoryDefinition("jupiter", "Jupiter", 4_335.0),
    TrajectoryDefinition("saturn", "Saturn", 10_760.0),
    TrajectoryDefinition("uranus", "Uranus", 30_685.0),
    TrajectoryDefinition("neptune", "Neptune", 60_190.0),
)
MAJOR_TRAJECTORY_IDS = frozenset(
    definition.body_id for definition in MAJOR_TRAJECTORY_DEFINITIONS
)

@dataclass(frozen=True)
class ProviderTrajectoryResult:
    requested_at_utc: datetime
    trails: tuple[OrbitTrail, ...]
    warnings: tuple[str, ...]

class TrajectorySourceChangedError(EphemerisProviderError):
    """Raised when one trail would otherwise combine incompatible sources."""

class EphemerisTrajectoryService:
    """Sample display trajectories through one provider-neutral state contract."""

    def __init__(
        self,
        provider: EphemerisProvider,
        sample_count: int = DEFAULT_SAMPLE_COUNT,
    ) -> None:
        if sample_count < 3 or sample_count % 2 == 0:
            raise ValueError("sample_count must be an odd integer of at least 3")
        self.provider = provider
        self.sample_count = sample_count

    def build_trails(
        self,
        requested_utc: datetime,
        object_ids: set[str] | None = None,
    ) -> ProviderTrajectoryResult:
        requested = ensure_utc(requested_utc)
        center_snapshot = self.provider.get_snapshot(requested)
        if center_snapshot.position_unit != "kilometer":
            raise EphemerisProviderError(
                "Trajectory sampling requires provider positions in kilometers; "
                f"received {center_snapshot.position_unit!r}."
            )

        selected_ids = MAJOR_TRAJECTORY_IDS if object_ids is None else object_ids
        snapshot_cache = {center_snapshot.requested_utc: center_snapshot}
        trails: list[OrbitTrail] = []
        warnings: list[str] = []

        for definition in MAJOR_TRAJECTORY_DEFINITIONS:
            if definition.body_id not in selected_ids:
                continue
            if definition.body_id not in center_snapshot.states:
                warnings.append(
                    f"{definition.display_name} is unavailable from "
                    f"{center_snapshot.model_id}; no trajectory was generated."
                )
                continue
            if (
                definition.origin_object_id is not None
                and definition.origin_object_id not in center_snapshot.states
            ):
                warnings.append(
                    f"{definition.display_name} requires "
                    f"{definition.origin_object_id} as its trail origin, but that "
                    "state is unavailable."
                )
                continue

            try:
                trails.append(
                    self._build_trail(
                        definition,
                        center_snapshot,
                        snapshot_cache,
                    )
                )
            except EphemerisProviderError as exc:
                warnings.append(f"{definition.display_name} trajectory omitted: {exc}")

        return ProviderTrajectoryResult(
            requested_at_utc=requested,
            trails=tuple(trails),
            warnings=tuple(warnings),
        )


    def _build_trail(
        self,
        definition: TrajectoryDefinition,
        center_snapshot: EphemerisSnapshot,
        snapshot_cache: dict[datetime, EphemerisSnapshot],
    ) -> OrbitTrail:
        half_window = timedelta(days=definition.window_days / 2.0)
        start = max(
            center_snapshot.requested_utc - half_window,
            center_snapshot.valid_from_utc,
        )
        stop = min(
            center_snapshot.requested_utc + half_window,
            center_snapshot.valid_until_utc,
        )
        if stop <= start:
            raise EphemerisProviderError(
                "the provider has no usable sampling window around the requested time"
            )

        window = stop - start
        points: list[OrbitTrailPoint] = []
        target_state = center_snapshot.states[definition.body_id]

        for index in range(self.sample_count):
            # Divide each full-window offset once. Multiplying a rounded interval
            # accumulates microseconds and can step beyond a clipped coverage edge.
            sample_time = start + (window * index) / (self.sample_count - 1)
            snapshot = snapshot_cache.get(sample_time)
            if snapshot is None:
                snapshot = self.provider.get_snapshot(sample_time)
                snapshot_cache[sample_time] = snapshot
            self._require_consistent_source(center_snapshot, snapshot)

            state = snapshot.states.get(definition.body_id)
            if state is None:
                raise EphemerisProviderError(
                    f"{snapshot.model_id} did not return {definition.body_id} at "
                    f"{sample_time.isoformat()}"
                )
            self._require_consistent_state(target_state, state)
            position = state.position_km
            if definition.origin_object_id is not None:
                origin_state = snapshot.states.get(definition.origin_object_id)
                if origin_state is None:
                    raise EphemerisProviderError(
                        f"{snapshot.model_id} did not return "
                        f"{definition.origin_object_id} at {sample_time.isoformat()}"
                    )
                expected_origin_state = center_snapshot.states[
                    definition.origin_object_id
                ]
                self._require_consistent_state(expected_origin_state, origin_state)
                position = _subtract_vectors(position, origin_state.position_km)

            if not all(isfinite(component) for component in position):
                raise EphemerisProviderError(
                    f"{definition.display_name} returned a non-finite position at "
                    f"{sample_time.isoformat()}"
                )

            points.append(
                OrbitTrailPoint(
                    epoch_utc=sample_time,
                    position_km=Vector3Kilometers(
                        x_km=position[0],
                        y_km=position[1],
                        z_km=position[2],
                    ),
                )
            )

        limitations = list(
            dict.fromkeys(
                (
                    *center_snapshot.known_limitations,
                    *target_state.known_limitations,
                    (
                        "The line is a finite set of ephemeris samples joined for "
                        "display; it is not a propagated conic or a spacecraft flight path."
                    ),
                )
            )
        )
        if definition.origin_object_id is not None:
            limitations.append(
                "Moon points are Moon-center minus Earth-geocenter vectors at each "
                "sample epoch; the viewer translates this Earth-relative trail to "
                "Earth's currently displayed position."
            )

        source = SourceRecord(
            source_id=f"{center_snapshot.provider_id}-{center_snapshot.model_id}-trajectories",
            name=f"{center_snapshot.model_label} sampled trajectories",
            provider=center_snapshot.provider_label,
            provider_url=center_snapshot.source_url,
            license_name=center_snapshot.source_license,
            tier=SourceTier(center_snapshot.source_tier),
            badge_label=center_snapshot.badge_label,
            notes=(
                "Positions are sampled through the active EphemerisProvider at "
                "explicit UTC epochs and retain its scientific frame, units, and "
                "computational timescale. Planetary display-window reference: "
                f"{TRAJECTORY_WINDOW_SOURCE_URL}; Moon period reference: "
                f"{MOON_PERIOD_SOURCE_URL}."
            ),
        )
        target_definition = target_state.target_definition
        if definition.origin_object_id is not None:
            target_definition = (
                f"{target_definition}, relative to "
                f"{center_snapshot.states[definition.origin_object_id].target_definition}"
            )


        return OrbitTrail(
            object_id=definition.body_id,
            name=definition.display_name,
            origin_body=definition.origin_label,
            origin_object_id=definition.origin_object_id,
            reference_frame=center_snapshot.reference_frame,
            position_unit=center_snapshot.position_unit,
            computational_timescale=center_snapshot.computational_timescale,
            provider_id=center_snapshot.provider_id,
            model_id=center_snapshot.model_id,
            precision=center_snapshot.precision,
            offline=center_snapshot.offline,
            requested_at_utc=center_snapshot.requested_utc,
            window_start_utc=start,
            window_end_utc=stop,
            target_definition=target_definition,
            source=source,
            data_quality=DataQualityBadge(
                label=center_snapshot.badge_label,
                tier=source.tier,
                summary=(
                    f"{definition.display_name} trajectory sampled from "
                    f"{center_snapshot.model_label}."
                ),
            ),
            points=points,
            known_limitations=limitations,
            fallback_reason=center_snapshot.fallback_reason,
        )

    @staticmethod
    def _require_consistent_state(expected: BodyState, actual: BodyState) -> None:
        expected_signature = (
            expected.body_id,
            expected.origin,
            expected.reference_frame,
            expected.computational_timescale,
            expected.provider_id,
            expected.model_id,
        )
        actual_signature = (
            actual.body_id,
            actual.origin,
            actual.reference_frame,
            actual.computational_timescale,
            actual.provider_id,
            actual.model_id,
        )
        if actual_signature != expected_signature:
            raise TrajectorySourceChangedError(
                "a body's identity, frame, origin, provider, model, or timescale "
                "changed inside the requested sampling window"
            )

    @staticmethod
    def _require_consistent_source(
        expected: EphemerisSnapshot,
        actual: EphemerisSnapshot,
    ) -> None:
        expected_signature = (
            expected.provider_id,
            expected.model_id,
            expected.reference_frame,
            expected.origin,
            expected.position_unit,
            expected.computational_timescale,
        )
        actual_signature = (
            actual.provider_id,
            actual.model_id,
            actual.reference_frame,
            actual.origin,
            actual.position_unit,
            actual.computational_timescale,
        )
        if actual_signature != expected_signature:
            raise TrajectorySourceChangedError(
                "the provider, model, frame, origin, unit, or timescale changed "
                "inside the requested sampling window"
            )

def _subtract_vectors(
    left: tuple[float, float, float],
    right: tuple[float, float, float],
) -> tuple[float, float, float]:
    return (
        left[0] - right[0],
        left[1] - right[1],
        left[2] - right[2],
    )

