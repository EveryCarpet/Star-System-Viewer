from __future__ import annotations

from datetime import datetime, timezone

JULIAN_DATE_UNIX_EPOCH = 2_440_587.5
SECONDS_PER_DAY = 86_400.0
MODEL_VALID_FROM_UTC = datetime(1800, 1, 1, tzinfo=timezone.utc)
MODEL_VALID_UNTIL_UTC = datetime(2050, 12, 31, 23, 59, 59, tzinfo=timezone.utc)


class SimulationTimeError(ValueError):
    """Raised when a requested simulation timestamp is invalid or unsupported."""


def ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise SimulationTimeError("Simulation timestamps must include an explicit UTC offset.")
    return value.astimezone(timezone.utc)


def parse_utc_timestamp(value: str) -> datetime:
    normalized = value.strip()
    if normalized.endswith(("Z", "z")):
        normalized = normalized[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise SimulationTimeError(
            "Use an ISO 8601 timestamp with an explicit offset, for example 2026-08-28T16:00:00Z."
        ) from exc
    return ensure_utc(parsed)


def julian_date_utc(value: datetime) -> float:
    utc_value = ensure_utc(value)
    return JULIAN_DATE_UNIX_EPOCH + utc_value.timestamp() / SECONDS_PER_DAY


def validate_model_time(value: datetime) -> datetime:
    utc_value = ensure_utc(value)
    if not MODEL_VALID_FROM_UTC <= utc_value <= MODEL_VALID_UNTIL_UTC:
        raise SimulationTimeError(
            "The JPL approximate planetary model supports UTC dates from "
            f"{MODEL_VALID_FROM_UTC.isoformat()} through {MODEL_VALID_UNTIL_UTC.isoformat()}."
        )
    return utc_value
