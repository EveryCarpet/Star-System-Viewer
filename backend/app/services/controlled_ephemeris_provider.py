"""Atomic selection/fallback and a rate-limited, memory-only development comparison."""
from __future__ import annotations

from collections import deque
from dataclasses import replace
from datetime import datetime
from threading import RLock
from time import monotonic
from types import MappingProxyType
from typing import Callable, Literal

from .ephemeris_provider import (
    EphemerisProvider, EphemerisOutOfRangeError, EphemerisSnapshot, ProviderSelectionMetadata,
)
from .ephemeris_shadow import ShadowReport, compare_snapshots
from .local_de440_ephemeris_provider import PROVIDER_ID as DE440_ID
from ..simulation_time import SimulationTimeError, ensure_utc

SHADOW_REPORT_LIMIT = 16
SHADOW_INTERVAL_SECONDS = 2.0
FAILURE_RETRY_SECONDS = 30.0
FAILURE_MESSAGES = {
    "missing_kernel": "Local DE440s kernel not found.",
    "integrity_failure": "Local DE440s kernel integrity check failed.",
    "unsupported_physical_target": "DE440s does not supply every requested physical center; no barycenter substitution was made.",
    "out_of_coverage": "The requested epoch is outside DE440s kernel coverage.",
    "time_conversion_failure": "Local UTC-to-TDB conversion failed.",
    "kernel_evaluation_failure": "Local DE440s evaluation failed.",
}


class ControlledEphemerisProvider:
    def __init__(self, fallback: EphemerisProvider, primary: EphemerisProvider | None, *,
                 mode: Literal["approximate", "de440s", "shadow"], physical_targets: tuple[str, ...],
                 clock: Callable[[], float] = monotonic):
        self.fallback, self.primary = fallback, primary
        self.mode, self.physical_targets = mode, physical_targets
        self._clock = clock
        self._lock = RLock()
        self._reports: deque[ShadowReport] = deque(maxlen=SHADOW_REPORT_LIMIT)
        self._next_shadow = float("-inf")
        self._retry_at = float("-inf")
        self._failure_code: str | None = None

    def _candidate(self, requested: datetime) -> tuple[EphemerisSnapshot | None, str | None]:
        if self._clock() < self._retry_at:
            return None, self._failure_code
        try:
            candidate = self.primary.get_snapshot(requested)
            if candidate.requested_utc != requested or candidate.position_unit != "kilometer":
                raise ValueError("Invalid candidate epoch or units")
            self._failure_code = None
            return candidate, None
        except Exception as error:
            code = "out_of_coverage" if isinstance(error, EphemerisOutOfRangeError) else getattr(
                error, "code", "kernel_evaluation_failure",
            )
            if code not in FAILURE_MESSAGES:
                code = "kernel_evaluation_failure"
            self._failure_code = code
            if code != "out_of_coverage":
                self._retry_at = self._clock() + FAILURE_RETRY_SECONDS
                # Release a failed mmap so a repaired local kernel can be opened on retry.
                self._close_primary()
            return None, code

    def get_snapshot(self, requested_utc: datetime) -> EphemerisSnapshot:
        requested = ensure_utc(requested_utc)
        with self._lock:
            if self.mode == "approximate":
                return self._annotate(self.fallback.get_snapshot(requested))
            if self.mode == "shadow":
                baseline = self.fallback.get_snapshot(requested)
                status = "throttled"
                if self._clock() >= self._next_shadow:
                    self._next_shadow = self._clock() + SHADOW_INTERVAL_SECONDS
                    candidate, code = self._candidate(requested)
                    try:
                        self._reports.append(compare_snapshots(
                            baseline, candidate, self.physical_targets, code, FAILURE_MESSAGES.get(code),
                        ))
                        status = "recorded" if candidate else "candidate_unavailable"
                    except Exception:
                        # Diagnostic failure cannot change the scientific/display result.
                        status = "comparison_failed"
                return self._annotate(baseline, shadow_status=status)

            candidate, code = self._candidate(requested)
            if candidate is not None:
                if any(body_id not in candidate.states or candidate.states[body_id].kernel_target is None
                       or candidate.states[body_id].kernel_target.target_kind != "physical_center"
                       for body_id in self.physical_targets):
                    code = "unsupported_physical_target"
                else:
                    return self._annotate(replace(candidate, states=MappingProxyType({
                        body_id: candidate.states[body_id] for body_id in self.physical_targets
                    })))
            reason = FAILURE_MESSAGES[code]
            try:
                baseline = self.fallback.get_snapshot(requested)
            except SimulationTimeError as error:
                raise SimulationTimeError(
                    f"DE440s unavailable ({code}); approximate fallback also unavailable: {error}"
                ) from error
            result = replace(baseline, fallback_reason=reason, known_limitations=(
                f"The approximate provider was used: {reason}", *baseline.known_limitations,
            ))
            return self._annotate(result, code=code, attempted=candidate)

    def _annotate(self, snapshot: EphemerisSnapshot, *, code: str | None = None,
                  attempted: EphemerisSnapshot | None = None, shadow_status: str = "disabled") -> EphemerisSnapshot:
        return replace(snapshot, selection=ProviderSelectionMetadata(
            mode=self.mode,
            selected_provider_id=DE440_ID if self.mode == "de440s" else snapshot.provider_id,
            actual_provider_id=snapshot.provider_id, requested_physical_targets=self.physical_targets,
            fallback_code=code, fallback_reason=snapshot.fallback_reason,
            attempted_model_id="DE440s" if self.mode != "approximate" else None,
            attempted_kernel=attempted.kernel if attempted else None,
            retry_after_seconds=max(0, self._retry_at - self._clock()), shadow_status=shadow_status,
        ))

    def shadow_reports(self) -> tuple[ShadowReport, ...]:
        with self._lock:
            return tuple(self._reports)

    def _close_primary(self) -> None:
        close = getattr(self.primary, "close", None)
        if close:
            try:
                close()
            except Exception:
                pass  # Cleanup must not suppress fallback or create per-frame log noise.

    def close(self) -> None:
        with self._lock:
            self._close_primary()
            self._reports.clear()
            self._next_shadow = self._retry_at = float("-inf")
            self._failure_code = None
