from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from types import MappingProxyType
from typing import Any

from .ephemeris_provider import (
    BodyState,
    EphemerisOutOfRangeError,
    EphemerisSnapshot,
    EphemerisUnavailableError,
)
from .time_scales import utc_to_tdb_epoch

PROVIDER_ID = "jpl-development-ephemeris-local"
PROVIDER_LABEL = "NASA/JPL Development Ephemeris"
MODEL_ID = "DE440s"
MODEL_LABEL = "JPL Planetary and Lunar Ephemeris DE440s"
PRECISION = "high"
COMPUTATIONAL_TIMESCALE = "TDB converted from requested UTC with Skyfield"
ORIGIN = "Sun center"
REFERENCE_FRAME = "Heliocentric ecliptic and equinox of J2000 (ECLIPJ2000)"
POSITION_UNIT = "kilometer"
SOURCE_URL = "https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de440s.bsp"

# The compact kernel reports this exact segment span in TDB Julian days.
DE440S_START_TDB_JD = 2_396_752.5
DE440S_END_TDB_JD = 2_506_352.5
DE440S_VALID_FROM_UTC = datetime(1849, 12, 26, tzinfo=timezone.utc)
DE440S_VALID_UNTIL_UTC = datetime(2150, 1, 21, 23, 58, 50, tzinfo=timezone.utc)

SYSTEM_BARYCENTER_LIMITATION = (
    "DE440s contains planetary-system barycenter segments, rather than center-of-body "
    "segments, for Mars, Jupiter, Saturn, Uranus, and Neptune; those five display states "
    "are identified as system barycenters."
)
MODEL_LIMITATIONS = (
    SYSTEM_BARYCENTER_LIMITATION,
    "States are simultaneous geometric heliocentric vectors; no observer light-time, aberration, or topocentric correction is applied.",
    "UTC conversion uses Skyfield's bundled leap-second table. Future UTC dates cannot include leap seconds that have not yet been announced.",
    "The local DE440s kernel covers TDB JD 2396752.5 through 2506352.5 (approximately 1849-12-26 through 2150-01-21 UTC).",
)


@dataclass(frozen=True)
class _Target:
    body_id: str
    display_name: str
    object_type: str
    kernel_name: str
    target_definition: str
    known_limitations: tuple[str, ...] = ()


TARGETS = (
    _Target("mercury", "Mercury", "planet", "mercury", "Mercury center"),
    _Target("venus", "Venus", "planet", "venus", "Venus center"),
    _Target("earth", "Earth", "planet", "earth", "Earth geocenter (NAIF body 399)"),
    _Target("moon", "Moon", "moon", "moon", "Moon center (NAIF body 301)"),
    _Target(
        "mars",
        "Mars",
        "planet",
        "mars barycenter",
        "Mars planetary-system barycenter (NAIF body 4)",
        (SYSTEM_BARYCENTER_LIMITATION,),
    ),
    _Target(
        "jupiter",
        "Jupiter",
        "planet",
        "jupiter barycenter",
        "Jupiter planetary-system barycenter (NAIF body 5)",
        (SYSTEM_BARYCENTER_LIMITATION,),
    ),
    _Target(
        "saturn",
        "Saturn",
        "planet",
        "saturn barycenter",
        "Saturn planetary-system barycenter (NAIF body 6)",
        (SYSTEM_BARYCENTER_LIMITATION,),
    ),
    _Target(
        "uranus",
        "Uranus",
        "planet",
        "uranus barycenter",
        "Uranus planetary-system barycenter (NAIF body 7)",
        (SYSTEM_BARYCENTER_LIMITATION,),
    ),
    _Target(
        "neptune",
        "Neptune",
        "planet",
        "neptune barycenter",
        "Neptune planetary-system barycenter (NAIF body 8)",
        (SYSTEM_BARYCENTER_LIMITATION,),
    ),
)


class LocalDe440EphemerisProvider:
    """Read high-precision planetary and lunar states from a local DE440s SPK."""

    def __init__(self, kernel_path: Path) -> None:
        self.kernel_path = Path(kernel_path)
        self._kernel: Any | None = None
        self._frame: Any | None = None
        self._load_lock = RLock()

    def get_snapshot(self, requested_utc: datetime) -> EphemerisSnapshot:
        epoch = utc_to_tdb_epoch(requested_utc)
        if not DE440S_START_TDB_JD <= epoch.julian_date_tdb < DE440S_END_TDB_JD:
            raise EphemerisOutOfRangeError(
                "DE440s supports approximately 1849-12-26 through 2150-01-21 UTC; "
                f"received {epoch.requested_utc.isoformat()}."
            )

        kernel, frame = self._load_kernel()
        try:
            sun_barycentric = kernel["sun"].at(epoch.skyfield_time)
            states: dict[str, BodyState] = {
                "sun": BodyState(
                    body_id="sun",
                    display_name="Sun",
                    object_type="star",
                    position_km=(0.0, 0.0, 0.0),
                    velocity_km_s=(0.0, 0.0, 0.0),
                    origin=ORIGIN,
                    reference_frame=REFERENCE_FRAME,
                    evaluation_epoch_utc=epoch.requested_utc,
                    computational_timescale=COMPUTATIONAL_TIMESCALE,
                    provider_id=PROVIDER_ID,
                    model_id=MODEL_ID,
                    target_definition="Sun center, defining the heliocentric origin",
                )
            }
            for target in TARGETS:
                relative_state = kernel[target.kernel_name].at(epoch.skyfield_time) - sun_barycentric
                position, velocity = relative_state.frame_xyz_and_velocity(frame)
                states[target.body_id] = BodyState(
                    body_id=target.body_id,
                    display_name=target.display_name,
                    object_type=target.object_type,
                    position_km=tuple(float(component) for component in position.km),
                    velocity_km_s=tuple(float(component) for component in velocity.km_per_s),
                    origin=ORIGIN,
                    reference_frame=REFERENCE_FRAME,
                    evaluation_epoch_utc=epoch.requested_utc,
                    computational_timescale=COMPUTATIONAL_TIMESCALE,
                    provider_id=PROVIDER_ID,
                    model_id=MODEL_ID,
                    target_definition=target.target_definition,
                    known_limitations=target.known_limitations,
                )
        except Exception as exc:
            raise EphemerisUnavailableError(
                f"DE440s could not evaluate the requested state ({type(exc).__name__})."
            ) from exc

        return EphemerisSnapshot(
            requested_utc=epoch.requested_utc,
            provider_id=PROVIDER_ID,
            provider_label=PROVIDER_LABEL,
            model_id=MODEL_ID,
            model_label=MODEL_LABEL,
            precision=PRECISION,
            computational_timescale=COMPUTATIONAL_TIMESCALE,
            states=MappingProxyType(states),
            origin=ORIGIN,
            reference_frame=REFERENCE_FRAME,
            position_unit=POSITION_UNIT,
            source_url=SOURCE_URL,
            source_license="NASA/JPL public technical data; follow NAIF attribution guidance",
            source_tier="authoritative",
            badge_label="JPL DE440s",
            quality_summary=(
                "Local high-precision JPL Development Ephemeris state evaluated at TDB; "
                "Earth and Moon are separate center states."
            ),
            offline=True,
            valid_from_utc=DE440S_VALID_FROM_UTC,
            valid_until_utc=DE440S_VALID_UNTIL_UTC,
            julian_date_utc=epoch.julian_date_utc,
            julian_date_tt=epoch.julian_date_tt,
            julian_date_tdb=epoch.julian_date_tdb,
            known_limitations=MODEL_LIMITATIONS,
        )

    def _load_kernel(self) -> tuple[Any, Any]:
        if self._kernel is not None and self._frame is not None:
            return self._kernel, self._frame

        with self._load_lock:
            if self._kernel is not None and self._frame is not None:
                return self._kernel, self._frame
            if not self.kernel_path.is_file():
                raise EphemerisUnavailableError(
                    "Local DE440s kernel not found. The host must install the documented kernel."
                )
            try:
                from skyfield.api import load_file
                from skyfield.framelib import ecliptic_J2000_frame

                self._kernel = load_file(str(self.kernel_path))
                self._frame = ecliptic_J2000_frame
            except ImportError as exc:
                raise EphemerisUnavailableError(
                    "Skyfield is not installed; run the documented backend setup command."
                ) from exc
            except Exception as exc:
                raise EphemerisUnavailableError(
                    f"Local DE440s kernel could not be opened ({type(exc).__name__}); the host should verify the kernel."
                ) from exc

        return self._kernel, self._frame

    def close(self) -> None:
        """Release the local SPK handle when the application or a test shuts down."""

        with self._load_lock:
            if self._kernel is not None:
                self._kernel.close()
            self._kernel = None
            self._frame = None
