"""Local model differences, not observational errors or estimates of uncertainty."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import sqrt

from .approximate_ephemeris_provider import PROVIDER_ID as APPROXIMATE_ID, REFERENCE_FRAME as APPROXIMATE_FRAME
from .local_de440_ephemeris_provider import PROVIDER_ID as DE440_ID, REFERENCE_FRAME as DE440_FRAME
from .ephemeris_provider import BodyState, EphemerisSnapshot, KernelMetadata, Vector3


@dataclass(frozen=True)
class ShadowTargetComparison:
    body_id: str
    status: str
    reason: str | None
    baseline: BodyState | None
    candidate: BodyState | None
    delta_position_km: Vector3 | None = None
    position_delta_norm_km: float | None = None
    delta_velocity_km_s: Vector3 | None = None
    velocity_delta_norm_km_s: float | None = None


@dataclass(frozen=True)
class ShadowReport:
    requested_utc: datetime
    baseline_provider_id: str
    baseline_model_id: str
    candidate_provider_id: str | None
    candidate_model_id: str
    candidate_kernel: KernelMetadata | None
    fallback_code: str | None
    fallback_reason: str | None
    display_fallback_used: bool
    comparisons: tuple[ShadowTargetComparison, ...]
    delta_convention: str = "candidate minus baseline; kilometer and kilometer/second"


def compare_snapshots(baseline: EphemerisSnapshot, candidate: EphemerisSnapshot | None,
                      targets: tuple[str, ...], code: str | None, reason: str | None) -> ShadowReport:
    comparisons = []
    for body_id in targets:
        left = baseline.states.get(body_id)
        right = candidate.states.get(body_id) if candidate else None
        skip = None
        if candidate is None:
            skip = "candidate_unavailable"
        elif candidate.requested_utc != baseline.requested_utc:
            skip = "epoch_mismatch"
        elif left is None or right is None:
            skip = "target_missing_from_one_provider"
        elif body_id == "earth":
            skip = "approximate_earth_is_emb_not_geocenter"
        elif right.kernel_target is None or right.kernel_target.target_kind != "physical_center":
            skip = "unsupported_physical_target"
        # These are the two documented spellings of the same fixed mean J2000 ecliptic frame.
        # Never infer equivalence for an arbitrary future provider's frame or target.
        elif not (baseline.provider_id == APPROXIMATE_ID and candidate.provider_id == DE440_ID
                  and body_id in ("sun", "mercury", "venus")
                  and right.kernel_target.target_naif_id == {"sun": 10, "mercury": 199, "venus": 299}[body_id]
                  and left.reference_frame == APPROXIMATE_FRAME and right.reference_frame == DE440_FRAME
                  and left.origin == right.origin == "Sun center"
                  and right.kernel_target.origin_naif_id == 10
                  and baseline.position_unit == candidate.position_unit == "kilometer"
                  and left.evaluation_epoch_utc == right.evaluation_epoch_utc == baseline.requested_utc):
            skip = "unverified_target_frame_or_origin_equivalence"
        if skip:
            comparisons.append(ShadowTargetComparison(body_id, "skipped", skip, left, right))
            continue
        delta = tuple(b - a for a, b in zip(left.position_km, right.position_km))
        velocity = None
        if left.velocity_km_s is not None and right.velocity_km_s is not None:
            velocity = tuple(b - a for a, b in zip(left.velocity_km_s, right.velocity_km_s))
        comparisons.append(ShadowTargetComparison(
            body_id, "compared", None, left, right, delta, _norm(delta),
            velocity, _norm(velocity) if velocity is not None else None,
        ))
    return ShadowReport(
        baseline.requested_utc, baseline.provider_id, baseline.model_id,
        candidate.provider_id if candidate else None, candidate.model_id if candidate else "DE440s",
        candidate.kernel if candidate else None, code, reason, False, tuple(comparisons),
    )


def _norm(vector: Vector3) -> float:
    return sqrt(sum(component * component for component in vector))
