"""Opt-in DE440s contract evaluator. The viewer's legacy provider is not switched."""
from __future__ import annotations

from datetime import datetime
from hashlib import file_digest
from pathlib import Path
from threading import RLock
from types import MappingProxyType
from typing import Any

from ..simulation_time import SECONDS_PER_DAY, ensure_utc, julian_date_utc
from .astronomy_time import (
    AstronomyTimeConverter, JulianDateParts, select_astronomy_time_converter, utc_from_tdb_parts,
)
from .de440_kernel import KernelGraph
from .ephemeris_provider import (
    BodyState, EphemerisOutOfRangeError, EphemerisProviderError, EphemerisSnapshot, EphemerisUnavailableError,
    KernelMetadata, KernelSegmentMetadata, KernelTargetMetadata,
)
from .local_de440_ephemeris_provider import (
    PROVIDER_ID, PROVIDER_LABEL, MODEL_ID, MODEL_LABEL, PRECISION,
    COMPUTATIONAL_TIMESCALE, ORIGIN, REFERENCE_FRAME, POSITION_UNIT, SOURCE_URL,
)

# Existing local file verified against NAIF's official MD5 listing; never fetched at runtime.
DE440S_SHA256 = "c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2"


def _coverage_utc_bounds(graph: KernelGraph) -> tuple[datetime, datetime]:
    # Civil metadata uses the same bundled tables as utc_from_tdb_parts.
    # Its nearest-microsecond inverse may round outside the exact TDB range.
    # Move inward by at most two datetime ticks, never relax kernel validation.
    converter = select_astronomy_time_converter()
    bounds = []
    for jd, direction in ((graph.start_jd, 1), (graph.end_jd, -1)):
        candidate = utc_from_tdb_parts(JulianDateParts(jd, 0, "tdb"))
        for _ in range(3):
            try:
                graph.check_epoch(converter.from_utc(candidate).tdb)
            except EphemerisOutOfRangeError:
                candidate += direction * datetime.resolution
            else:
                bounds.append(candidate)
                break
        else:
            raise EphemerisUnavailableError(
                "DE440s civil coverage bounds could not be represented safely.",
                code="time_conversion_failure",
            )
    return bounds[0], bounds[1]


class ValidatedDe440EphemerisProvider:
    def __init__(
        self, kernel_path: Path, time_converter: AstronomyTimeConverter | None = None,
    ) -> None:
        self.kernel_path = Path(kernel_path)
        self._converter = time_converter
        self._kernel: Any | None = None
        self._graph: KernelGraph | None = None
        self._rotation: Any | None = None
        self._coverage_utc: tuple[datetime, datetime] | None = None
        self._lock = RLock()

    def _load(self) -> None:
        if self._kernel is not None:
            return
        if not self.kernel_path.is_file():
            raise EphemerisUnavailableError("Local DE440s kernel not found.", code="missing_kernel")
        from jplephem.spk import SPK
        from skyfield.framelib import ecliptic_J2000_frame

        try:
            kernel = SPK.open(self.kernel_path)
        except Exception as error:
            raise EphemerisUnavailableError(
                "Local DE440s kernel could not be opened or validated.", code="integrity_failure",
            ) from error
        try:
            # Hash the same open file that will be evaluated, not a second path lookup.
            stream = kernel.daf.file
            position = stream.tell()
            stream.seek(0)
            digest = file_digest(stream, "sha256").hexdigest()
            stream.seek(position)
            if digest != DE440S_SHA256:
                raise EphemerisUnavailableError(
                    "DE440s integrity check failed; unsupported or corrupt kernel.", code="integrity_failure",
                )
            graph = KernelGraph(kernel.segments)
            rotation = ecliptic_J2000_frame.rotation_at(None)
            try:
                coverage_utc = _coverage_utc_bounds(graph)
            except EphemerisProviderError:
                raise
            except Exception as error:
                raise EphemerisUnavailableError(
                    "Local DE440s civil coverage conversion failed.",
                    code="time_conversion_failure",
                ) from error
        except Exception:
            kernel.close()
            raise
        self._graph, self._rotation, self._kernel = graph, rotation, kernel
        self._coverage_utc = coverage_utc

    def _barycentric_icrf(self, target_id, epoch, cache):
        import numpy as np
        position, velocity = np.zeros(3), np.zeros(3)
        for segment in self._graph.chain(target_id):
            key = (segment.center, segment.target)
            if key not in cache:
                # Keep the fractional day separate all the way into Chebyshev evaluation.
                p, v_per_day = segment.compute_and_differentiate(epoch.part1, epoch.part2)
                if not np.isfinite(p).all() or not np.isfinite(v_per_day).all():
                    raise EphemerisUnavailableError("DE440s returned non-finite state components.")
                cache[key] = p, v_per_day / SECONDS_PER_DAY
            p, v = cache[key]
            position += p
            velocity += v
        return position, velocity

    def get_snapshot(self, requested_utc: datetime) -> EphemerisSnapshot:
        requested = ensure_utc(requested_utc)
        with self._lock:
            try:
                self._load()
                try:
                    converter = self._converter if self._converter is not None else select_astronomy_time_converter()
                    epoch = converter.from_utc(requested)
                    if epoch.requested_utc != requested:
                        raise ValueError("Time converter returned a different request epoch.")
                except Exception as error:
                    raise EphemerisUnavailableError(
                        "Local UTC-to-TDB conversion failed.", code="time_conversion_failure",
                    ) from error
                graph = self._graph
                graph.check_epoch(epoch.tdb)
                cache = {}
                sun_position, sun_velocity = self._barycentric_icrf(10, epoch.tdb, cache)
                states = {}
                for target in graph.targets:
                    p, v = self._barycentric_icrf(target.naif_id, epoch.tdb, cache)
                    position = self._rotation @ (p - sun_position)
                    velocity = self._rotation @ (v - sun_velocity)
                    definition = (
                        f"{target.name} (NAIF {target.naif_id})"
                        if target.kind == "system_barycenter"
                        else f"{target.name} physical center (NAIF {target.naif_id})"
                    )
                    limitations = (
                        ("System barycenter, not the physical planet center; no center correction is invented.",)
                        if target.kind == "system_barycenter" else ()
                    )
                    states[target.body_id] = BodyState(
                        body_id=target.body_id, display_name=target.name, object_type=target.object_type,
                        position_km=tuple(float(n) for n in position),
                        velocity_km_s=tuple(float(n) for n in velocity),
                        origin=ORIGIN, reference_frame=REFERENCE_FRAME, evaluation_epoch_utc=requested,
                        computational_timescale=COMPUTATIONAL_TIMESCALE,
                        provider_id=PROVIDER_ID, model_id=MODEL_ID, target_definition=definition,
                        known_limitations=limitations,
                        kernel_target=KernelTargetMetadata(
                            target.naif_id, target.kind, 10,
                            tuple((s.center, s.target) for s in target.chain),
                        ),
                    )
                kernel_metadata = KernelMetadata(
                    name="de440s.bsp", sha256=DE440S_SHA256, source_url=SOURCE_URL,
                    evaluation_method="jplephem type-2 Chebyshev evaluation with two-part JD(TDB)",
                    input_frame="ICRF/J2000 (NAIF frame 1)", output_frame=REFERENCE_FRAME,
                    output_origin_naif_id=10, evaluation_tdb=epoch.tdb,
                    coverage_start_jd_tdb=graph.start_jd, coverage_end_jd_tdb=graph.end_jd,
                    coverage_end_inclusive=True, available_naif_ids=graph.available_ids,
                    segments=tuple(KernelSegmentMetadata(
                        s.center, s.target, s.frame, s.data_type, s.start_jd, s.end_jd,
                    ) for s in graph.segments),
                    time_converter_id=epoch.converter_id, time_provisional=epoch.provisional,
                )
                limits = (
                    "Simultaneous geometric heliocentric states; no light-time, aberration or topocentric correction.",
                    "Planet object IDs/types are catalog compatibility categories; kernel_target identifies the actual physical center or system barycenter.",
                    "Coverage is authoritative in TDB; civil UTC coverage endpoints assume the bundled leap-second data.",
                    *epoch.warnings,
                )
                return EphemerisSnapshot(
                    requested_utc=requested, provider_id=PROVIDER_ID, provider_label=PROVIDER_LABEL,
                    model_id=MODEL_ID, model_label=MODEL_LABEL, precision=PRECISION,
                    computational_timescale=COMPUTATIONAL_TIMESCALE, states=MappingProxyType(states),
                    origin=ORIGIN, reference_frame=REFERENCE_FRAME, position_unit=POSITION_UNIT,
                    source_url=SOURCE_URL,
                    source_license="NASA/JPL public technical data; follow NAIF attribution guidance",
                    source_tier="authoritative", badge_label="JPL DE440s",
                    quality_summary="Local DE440s evaluated using two-part TDB; actual kernel target identity is disclosed per body.",
                    offline=True,
                    valid_from_utc=self._coverage_utc[0],
                    valid_until_utc=self._coverage_utc[1],
                    julian_date_utc=julian_date_utc(requested),
                    julian_date_tt=epoch.tt.value, julian_date_tdb=epoch.tdb.value,
                    known_limitations=limits, kernel=kernel_metadata, evaluation_time=epoch,
                )
            except EphemerisProviderError:
                raise
            except Exception as error:
                # The selection layer records bounded diagnostics, not per-frame tracebacks.
                raise EphemerisUnavailableError(
                    f"Local DE440s evaluation unavailable ({type(error).__name__}); the approximate fallback may be used."
                ) from error

    def close(self) -> None:
        with self._lock:
            if self._kernel is not None:
                self._kernel.close()
            self._kernel = self._graph = self._rotation = None
            self._coverage_utc = None
