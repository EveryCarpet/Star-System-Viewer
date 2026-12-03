from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Mapping, Protocol, Tuple, runtime_checkable

from .astronomy_time import EphemerisTimeScales, JulianDateParts

Vector3 = Tuple[float, float, float]


class EphemerisProviderError(RuntimeError):
    """Base error for a provider that cannot produce the requested snapshot."""


class EphemerisUnavailableError(EphemerisProviderError):
    """Raised when a provider's local runtime data is unavailable or unreadable."""

    def __init__(self, message: str, *, code: str = "kernel_evaluation_failure") -> None:
        super().__init__(message)
        self.code = code


class EphemerisOutOfRangeError(EphemerisProviderError):
    """Raised when a requested instant lies outside a provider's data span."""


@dataclass(frozen=True)
class KernelTargetMetadata:
    target_naif_id: int
    target_kind: Literal["physical_center", "system_barycenter"]
    origin_naif_id: int
    kernel_chain: tuple[tuple[int, int], ...]


@dataclass(frozen=True)
class KernelSegmentMetadata:
    center_naif_id: int
    target_naif_id: int
    frame_naif_id: int
    spk_data_type: int
    start_jd_tdb: float
    end_jd_tdb: float


@dataclass(frozen=True)
class KernelMetadata:
    name: str
    sha256: str
    source_url: str
    evaluation_method: str
    input_frame: str
    output_frame: str
    output_origin_naif_id: int
    evaluation_tdb: JulianDateParts
    coverage_start_jd_tdb: float
    coverage_end_jd_tdb: float
    coverage_end_inclusive: bool
    available_naif_ids: tuple[int, ...]
    segments: tuple[KernelSegmentMetadata, ...]
    time_converter_id: str
    time_provisional: bool


@dataclass(frozen=True)
class BodyState:
    """Provider-neutral scientific state before API or renderer conversion."""

    body_id: str
    display_name: str
    object_type: str
    position_km: Vector3
    velocity_km_s: Vector3 | None
    origin: str
    reference_frame: str
    evaluation_epoch_utc: datetime
    computational_timescale: str
    provider_id: str
    model_id: str
    target_definition: str
    known_limitations: tuple[str, ...] = ()
    kernel_target: KernelTargetMetadata | None = None


@dataclass(frozen=True)
class EphemerisSnapshot:
    requested_utc: datetime
    provider_id: str
    provider_label: str
    model_id: str
    model_label: str
    precision: str
    computational_timescale: str
    states: Mapping[str, BodyState]
    origin: str
    reference_frame: str
    position_unit: str
    source_url: str
    source_license: str
    source_tier: str
    badge_label: str
    quality_summary: str
    offline: bool
    valid_from_utc: datetime
    valid_until_utc: datetime
    julian_date_utc: float
    known_limitations: tuple[str, ...] = ()
    julian_date_tt: float | None = None
    julian_date_tdb: float | None = None
    fallback_reason: str | None = None
    kernel: KernelMetadata | None = None
    evaluation_time: EphemerisTimeScales | None = None
    selection: ProviderSelectionMetadata | None = None


@dataclass(frozen=True)
class ProviderSelectionMetadata:
    mode: Literal["approximate", "de440s", "shadow"]
    selected_provider_id: str
    actual_provider_id: str
    requested_physical_targets: tuple[str, ...]
    fallback_code: str | None = None
    fallback_reason: str | None = None
    attempted_model_id: str | None = None
    attempted_kernel: KernelMetadata | None = None
    retry_after_seconds: float = 0
    shadow_status: str = "disabled"


@runtime_checkable
class EphemerisProvider(Protocol):
    def get_snapshot(self, requested_utc: datetime) -> EphemerisSnapshot:
        """Return states for one explicitly UTC request epoch."""
        ...
