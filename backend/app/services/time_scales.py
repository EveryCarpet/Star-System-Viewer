from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from ..simulation_time import ensure_utc, julian_date_utc
from .ephemeris_provider import EphemerisUnavailableError
from .astronomy_time import select_astronomy_time_converter, skyfield_time_from_scales


@dataclass(frozen=True)
class TdbEpoch:
    """One requested UTC instant represented on the uniform TT and TDB scales."""

    requested_utc: datetime
    julian_date_utc: float
    julian_date_tt: float
    julian_date_tdb: float
    skyfield_time: Any = field(repr=False, compare=False)


def utc_to_tdb_epoch(value: datetime) -> TdbEpoch:
    """Compatibility shim; all UTC conversion belongs to astronomy_time."""

    requested_utc = ensure_utc(value)
    try:
        converted = select_astronomy_time_converter().from_utc(requested_utc)
        skyfield_time = skyfield_time_from_scales(converted)
    except EphemerisUnavailableError:
        raise
    except Exception as exc:
        raise EphemerisUnavailableError(
            "UTC-to-TDB conversion unavailable; the host should verify its packaged time data."
        ) from exc

    return TdbEpoch(
        requested_utc=requested_utc,
        julian_date_utc=julian_date_utc(requested_utc),
        julian_date_tt=converted.tt.value,
        julian_date_tdb=converted.tdb.value,
        skyfield_time=skyfield_time,
    )
