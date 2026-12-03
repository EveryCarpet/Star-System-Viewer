from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from threading import Lock

from ..models import (
    ArtificialSatellite,
    DataQualityBadge,
    SatelliteOrbitTrack,
    SatelliteOrbitTrackPoint,
    SatelliteOwnerKind,
    SourceRecord,
    SourceTier,
    Vector3Kilometers,
    Vector3KilometersPerSecond,
)
from .satellite_owners import satcat_owner_identity
from .legacy_satellite_cache import LegacySatelliteCache
from .public_catalog_provider import LEGACY_SATELLITE_GROUPS

CELESTRAK_GP_URL = "https://celestrak.org/NORAD/elements/gp.php"
CELESTRAK_SATCAT_URL = "https://celestrak.org/satcat/records.php"
DEFAULT_SATELLITE_GROUPS = LEGACY_SATELLITE_GROUPS
ALLOWED_SATELLITE_GROUPS = frozenset(DEFAULT_SATELLITE_GROUPS)
SATELLITE_LIMIT = 144
DEFAULT_TRACK_SAMPLE_COUNT = 72
logger = logging.getLogger(__name__)


def celestrak_source_record() -> SourceRecord:
    return SourceRecord(
        source_id="celestrak-gp-tle-sgp4",
        name="CelesTrak GP/TLE propagated with SGP4",
        provider="CelesTrak NORAD GP data",
        provider_url=CELESTRAK_GP_URL,
        license_name="Public CelesTrak GP data",
        tier=SourceTier.lower_precision,
        badge_label="CelesTrak TLE/SGP4",
        notes=(
            "Artificial satellite positions and orbit tracks are Earth-centered TEME coordinates propagated from "
            "public CelesTrak GP/TLE data with SGP4. Optional ownership comes only from the matching locally cached "
            "CelesTrak SATCAT OWNER field; missing ownership stays unknown. The default sample is balanced across stations, visual, weather, "
            "GPS operations, geosynchronous, and science groups. This layer is lower precision than JPL planetary "
            "ephemerides and is displayed as an approximate overlay. The compatibility TLE format cannot represent "
            "the full modern satellite catalog. A two-hour cache lifetime is not an orbital-accuracy guarantee."
        ),
    )


@dataclass(frozen=True)
class TleSet:
    name: str
    line_1: str
    line_2: str
    category: str

    @property
    def catalog_id(self) -> str:
        return self.line_1[2:7].strip() or _slugify(self.name)

    @property
    def object_id(self) -> str:
        return f"sat-{self.catalog_id.lower()}"


class SatelliteLayerService:
    def __init__(self, cache: LegacySatelliteCache) -> None:
        self._cache = cache
        self._cache_lock = Lock()

    def fetch_satellites(
        self,
        limit: int = SATELLITE_LIMIT,
        groups: tuple[str, ...] = DEFAULT_SATELLITE_GROUPS,
    ) -> list[ArtificialSatellite]:
        Satrec, jday = _load_sgp4()
        source = celestrak_source_record()
        epoch_utc = self._cache.now().replace(microsecond=0)
        jd, fraction = _to_julian_parts(jday, epoch_utc)

        tles = self._fetch_tles(groups, limit)
        try:
            owner_codes = self._cache.repository.satellite_owner_codes([_catalog_key(tle.catalog_id) for tle in tles])
        except Exception as exc:
            # Ownership enrichment must not make the orbital layer unavailable.
            logger.warning("Local SATCAT ownership unavailable: error_type=%s", type(exc).__name__)
            owner_codes = {}

        satellites: list[ArtificialSatellite] = []
        for tle in tles:
            owner_code = owner_codes.get(_catalog_key(tle.catalog_id))
            owner = satcat_owner_identity(owner_code) if owner_code else None
            sat = Satrec.twoline2rv(tle.line_1, tle.line_2)
            error_code, position, velocity = sat.sgp4(jd, fraction)
            if error_code != 0 or not _is_valid_vector(position) or not _is_valid_vector(velocity):
                continue
            satellites.append(
                ArtificialSatellite(
                    object_id=tle.object_id,
                    name=tle.name,
                    category=tle.category,
                    source=source,
                    data_quality=DataQualityBadge(
                        label=source.badge_label,
                        tier=source.tier,
                        summary=source.notes,
                    ),
                    epoch_utc=epoch_utc,
                    reference_frame="Earth-centered TEME from CelesTrak GP/TLE propagated with SGP4",
                    origin_body="earth",
                    position_km=Vector3Kilometers(x_km=position[0], y_km=position[1], z_km=position[2]),
                    velocity_km_s=Vector3KilometersPerSecond(
                        x_km_s=velocity[0],
                        y_km_s=velocity[1],
                        z_km_s=velocity[2],
                    ),
                    owner_code=owner.code if owner else None,
                    owner_name=owner.name if owner else None,
                    owner_kind=SatelliteOwnerKind(owner.kind) if owner else None,
                    owner_flag_emoji=owner.flag_emoji if owner else None,
                    owner_source_url=f"{CELESTRAK_SATCAT_URL}?CATNR={tle.catalog_id}" if owner else None,
                    tle_line_1=tle.line_1,
                    tle_line_2=tle.line_2,
                )
            )
        return satellites

    def fetch_satellite_orbit_tracks(
        self,
        limit: int = 72,
        sample_count: int = DEFAULT_TRACK_SAMPLE_COUNT,
        groups: tuple[str, ...] = DEFAULT_SATELLITE_GROUPS,
    ) -> list[SatelliteOrbitTrack]:
        Satrec, jday = _load_sgp4()
        source = celestrak_source_record()
        epoch_utc = self._cache.now().replace(microsecond=0)
        safe_sample_count = min(180, max(12, sample_count))
        tracks: list[SatelliteOrbitTrack] = []

        for tle in self._fetch_tles(groups, limit):
            sat = Satrec.twoline2rv(tle.line_1, tle.line_2)
            period_minutes = _orbital_period_minutes(sat)
            if period_minutes is None:
                continue

            start_utc = epoch_utc - timedelta(minutes=period_minutes / 2)
            step_seconds = period_minutes * 60 / safe_sample_count
            points: list[SatelliteOrbitTrackPoint] = []

            for index in range(safe_sample_count + 1):
                sample_epoch = start_utc + timedelta(seconds=step_seconds * index)
                jd, fraction = _to_julian_parts(jday, sample_epoch)
                error_code, position, _velocity = sat.sgp4(jd, fraction)
                if error_code != 0 or not _is_valid_vector(position):
                    continue
                points.append(
                    SatelliteOrbitTrackPoint(
                        epoch_utc=sample_epoch,
                        position_km=Vector3Kilometers(
                            x_km=position[0],
                            y_km=position[1],
                            z_km=position[2],
                        ),
                    )
                )

            if len(points) < 2:
                continue

            tracks.append(
                SatelliteOrbitTrack(
                    object_id=tle.object_id,
                    name=tle.name,
                    category=tle.category,
                    source=source,
                    data_quality=DataQualityBadge(
                        label=source.badge_label,
                        tier=source.tier,
                        summary=source.notes,
                    ),
                    reference_frame="Earth-centered TEME from CelesTrak GP/TLE propagated with SGP4",
                    origin_body="earth",
                    orbital_period_minutes=period_minutes,
                    points=points,
                )
            )
        return tracks

    # Compatibility wrappers for callers using the original station-only API.
    def fetch_station_satellites(self, limit: int = SATELLITE_LIMIT) -> list[ArtificialSatellite]:
        return self.fetch_satellites(limit=limit)

    def fetch_station_satellite_orbit_tracks(
        self,
        limit: int = 72,
        sample_count: int = DEFAULT_TRACK_SAMPLE_COUNT,
    ) -> list[SatelliteOrbitTrack]:
        return self.fetch_satellite_orbit_tracks(limit=limit, sample_count=sample_count)

    def _fetch_tles(self, groups: tuple[str, ...], limit: int) -> list[TleSet]:
        normalized_groups = _normalize_groups(groups)
        safe_limit = min(240, max(1, limit))
        with self._cache_lock:
            buckets: dict[str, list[TleSet]] = {}
            for group in normalized_groups:
                buckets[group] = [
                    TleSet(name=name, line_1=line_1, line_2=line_2, category=group)
                    for name, line_1, line_2 in self._cache.get_group(group)
                ]
            interleaved = _interleave_unique_tles(buckets, normalized_groups)
            return interleaved[:safe_limit]


def _normalize_groups(groups: tuple[str, ...]) -> tuple[str, ...]:
    normalized = tuple(dict.fromkeys(group.strip().lower() for group in groups if group.strip()))
    if not normalized:
        return DEFAULT_SATELLITE_GROUPS
    unsupported = sorted(set(normalized) - ALLOWED_SATELLITE_GROUPS)
    if unsupported:
        raise ValueError(f"Unsupported CelesTrak groups: {', '.join(unsupported)}")
    return normalized


def _interleave_unique_tles(
    buckets: dict[str, list[TleSet]],
    groups: tuple[str, ...],
) -> list[TleSet]:
    selected: list[TleSet] = []
    seen_catalog_ids: set[str] = set()
    indexes = {group: 0 for group in groups}

    while True:
        added_in_round = False
        for group in groups:
            entries = buckets[group]
            while indexes[group] < len(entries):
                candidate = entries[indexes[group]]
                indexes[group] += 1
                if candidate.catalog_id in seen_catalog_ids:
                    continue
                seen_catalog_ids.add(candidate.catalog_id)
                selected.append(candidate)
                added_in_round = True
                break
        if not added_in_round:
            return selected


def _load_sgp4():
    try:
        from sgp4.api import Satrec, jday
    except ImportError as exc:  # pragma: no cover - depends on local environment.
        raise RuntimeError("The sgp4 package is required for satellite propagation. Run backend setup again.") from exc
    return Satrec, jday


def _to_julian_parts(jday, epoch_utc: datetime) -> tuple[float, float]:
    return jday(
        epoch_utc.year,
        epoch_utc.month,
        epoch_utc.day,
        epoch_utc.hour,
        epoch_utc.minute,
        epoch_utc.second + epoch_utc.microsecond / 1_000_000,
    )


def _orbital_period_minutes(sat) -> float | None:
    mean_motion_rad_per_minute = getattr(sat, "no_kozai", None)
    if not isinstance(mean_motion_rad_per_minute, float) or mean_motion_rad_per_minute <= 0:
        return None
    period = (2 * math.pi) / mean_motion_rad_per_minute
    if not math.isfinite(period) or period <= 0:
        return None
    return period


def _is_valid_vector(values: tuple[float, float, float]) -> bool:
    return all(math.isfinite(value) for value in values)


def _catalog_key(value: str) -> str:
    stripped = value.strip()
    return str(int(stripped)) if stripped.isdigit() else stripped.lower()


def _slugify(value: str) -> str:
    return "-".join(part for part in value.lower().replace("/", " ").split() if part)
