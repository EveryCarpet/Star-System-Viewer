"""Offline, provider-neutral UTC/TAI/TT/TDB conversion; no ephemeris evaluation."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from hashlib import sha256
from importlib.resources import files
from math import isfinite
from typing import Any, Literal, Protocol, runtime_checkable

from ..simulation_time import SECONDS_PER_DAY, ensure_utc

TimeScale = Literal["utc", "tai", "tt", "tdb"]
UTC_JD_CONVENTION = "quasi-JD: fraction of actual UTC calendar day"


@dataclass(frozen=True)
class JulianDateParts:
    part1: float
    part2: float
    scale: TimeScale

    def __post_init__(self) -> None:
        if self.scale not in ("utc", "tai", "tt", "tdb"):
            raise ValueError("Unknown Julian Date timescale.")
        if not all(isfinite(part) for part in (self.part1, self.part2)):
            raise ValueError("Julian Date parts must be finite.")

    @property
    def value(self) -> float:
        """Convenience only; use the parts for precision-sensitive calculations."""
        return self.part1 + self.part2


@dataclass(frozen=True)
class EphemerisTimeScales:
    requested_utc: datetime
    utc: JulianDateParts
    tai: JulianDateParts
    tt: JulianDateParts
    tdb: JulianDateParts
    converter_id: str
    leap_second_source: str
    offline: bool
    provisional: bool
    warnings: tuple[str, ...]


@runtime_checkable
class AstronomyTimeConverter(Protocol):
    def from_utc(self, requested_utc: datetime) -> EphemerisTimeScales:
        ...


@dataclass(frozen=True)
class _BundledTimeData:
    timescale: Any
    version: str
    source: str
    first_transition_jd: float
    last_transition_jd: float


@lru_cache(maxsize=1)
def _builtin_time_data() -> _BundledTimeData:
    # Lazy imports keep an unavailable optional converter from breaking app startup.
    import skyfield
    from skyfield.api import load

    timescale = load.timescale(builtin=True)
    data_hash = sha256(files("skyfield").joinpath("data/iers.npz").read_bytes()).hexdigest()
    transitions = [float(jd) for jd in timescale.leap_dates if isfinite(jd)]
    if not transitions:
        raise ValueError("Packaged leap-second transitions are unavailable.")
    return _BundledTimeData(
        timescale=timescale,
        version=skyfield.__version__,
        source=(
            f"Skyfield {skyfield.__version__} bundled skyfield/data/iers.npz; "
            f"sha256={data_hash}; expiry not supplied"
        ),
        first_transition_jd=min(transitions),
        last_transition_jd=max(transitions),
    )


class SkyfieldAstronomyTimeConverter:
    def from_utc(self, requested_utc: datetime) -> EphemerisTimeScales:
        requested = ensure_utc(requested_utc)
        from skyfield.timelib import julian_day

        data = _builtin_time_data()
        timescale = data.timescale
        instant = timescale.from_datetime(requested)
        midnight_jd = float(julian_day(requested.year, requested.month, requested.day)) - 0.5
        midnight = timescale.utc(requested.year, requested.month, requested.day)
        tomorrow = timescale.utc(requested.year, requested.month, requested.day + 1)
        # UTC is not uniform: a positive-leap-second day contains 86401 SI seconds.
        # Let the library's packaged table determine day length, not a local leap table.
        day_seconds = (
            (tomorrow.whole - midnight.whole)
            + (tomorrow.tai_fraction - midnight.tai_fraction)
        ) * SECONDS_PER_DAY
        seconds_since_midnight = (
            requested.hour * 3600 + requested.minute * 60
            + requested.second + requested.microsecond / 1_000_000
        )
        utc = JulianDateParts(midnight_jd, float(seconds_since_midnight / day_seconds), "utc")
        warnings = []
        # No expiry is embedded in iers.npz. Do not mistake the last transition
        # for a promise that the offset stays valid until a later release date.
        if midnight_jd < data.first_transition_jd:
            warnings.append(
                "Requested UTC predates the bundled leap-transition span; historical "
                "UTC adjustments are not modeled and conversion is provisional."
            )
        if midnight_jd > data.last_transition_jd or (
            midnight_jd == data.last_transition_jd and seconds_since_midnight > 0
        ):
            warnings.append(
                "Bundled leap data has no published expiry; requested UTC is after "
                "its last recorded transition. The unchanged offset is assumed, "
                "so conversion is provisional."
            )
        return EphemerisTimeScales(
            requested_utc=requested,
            utc=utc,
            tai=JulianDateParts(float(instant.whole), float(instant.tai_fraction), "tai"),
            tt=JulianDateParts(float(instant.whole), float(instant.tt_fraction), "tt"),
            tdb=JulianDateParts(float(instant.whole), float(instant.tdb_fraction), "tdb"),
            converter_id=f"skyfield-{data.version}-builtin-offline-v1",
            leap_second_source=data.source,
            offline=True,
            provisional=bool(warnings),
            warnings=tuple(warnings),
        )


@lru_cache(maxsize=1)
def select_astronomy_time_converter() -> AstronomyTimeConverter:
    """The single application-level converter selection point."""
    return SkyfieldAstronomyTimeConverter()


def skyfield_time_from_scales(epoch: EphemerisTimeScales) -> Any:
    """Compatibility bridge for existing SPK code; no second UTC conversion.

    Reconstruct the identical TT parts to preserve existing kernel calculations.
    Skyfield exposes this same instant in TDB when evaluating an SPK.
    """
    return _builtin_time_data().timescale.tt_jd(epoch.tt.part1, epoch.tt.part2)


def utc_from_tdb_parts(epoch: JulianDateParts) -> datetime:
    """Represent kernel coverage in civil time; packaged-leap assumptions apply."""
    if epoch.scale != "tdb":
        raise ValueError("Coverage conversion requires TDB parts.")
    return _builtin_time_data().timescale.tdb_jd(epoch.part1, epoch.part2).utc_datetime()
