from __future__ import annotations

from datetime import datetime, timezone

from ..models import OrbitTrailResponse
from ..simulation_time import ensure_utc
from .ephemeris_provider import EphemerisProvider
from .ephemeris_trajectory_service import (
    MAJOR_TRAJECTORY_IDS,
    EphemerisTrajectoryService,
)
from .horizons_ephemeris import BODY_DEFINITIONS, JplHorizonsEphemerisProvider

HORIZONS_TRAJECTORY_IDS = frozenset(
    body.object_id
    for body in BODY_DEFINITIONS
    if body.object_id != "sun" and body.object_id not in MAJOR_TRAJECTORY_IDS
)


class OrbitTrailService:
    """Combine selected-provider major trails with supplemental Horizons trails."""

    def __init__(
        self,
        provider: EphemerisProvider,
        horizons_provider: JplHorizonsEphemerisProvider,
        major_sample_count: int = 129,
    ) -> None:
        self.major_service = EphemerisTrajectoryService(
            provider,
            sample_count=major_sample_count,
        )
        self.horizons_provider = horizons_provider

    def trails_at(
        self,
        requested_utc: datetime,
        object_ids: set[str] | None = None,
        allow_remote: bool = True,
    ) -> OrbitTrailResponse:
        requested = ensure_utc(requested_utc)
        requested_ids = (
            MAJOR_TRAJECTORY_IDS | HORIZONS_TRAJECTORY_IDS
            if object_ids is None
            else object_ids
        )
        major_ids = requested_ids & MAJOR_TRAJECTORY_IDS
        supplemental_ids = requested_ids & HORIZONS_TRAJECTORY_IDS
        unknown_ids = requested_ids - MAJOR_TRAJECTORY_IDS - HORIZONS_TRAJECTORY_IDS

        trails = []
        warnings = [
            f"Unknown trajectory object ID ignored: {object_id}"
            for object_id in sorted(unknown_ids)
        ]

        if major_ids:
            major_result = self.major_service.build_trails(requested, major_ids)
            trails.extend(major_result.trails)
            warnings.extend(major_result.warnings)

        if supplemental_ids:
            if not allow_remote:
                warnings.append("Supplemental remote trajectories are disabled in the public pilot; only local major-body trails are shown.")
                supplemental_ids = set()
        if supplemental_ids:
            try:
                trails.extend(
                    self.horizons_provider.fetch_orbit_trails(
                        object_ids=set(supplemental_ids),
                        center_utc=requested,
                    )
                )
            except Exception as exc:
                warnings.append(
                    "Supplemental JPL Horizons trajectories are unavailable; "
                    f"major-body trajectories remain usable. {exc}"
                )

        return OrbitTrailResponse(
            requested_at_utc=requested,
            generated_at_utc=datetime.now(timezone.utc),
            trails=trails,
            warnings=warnings,
        )

