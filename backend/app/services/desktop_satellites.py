"""Bounded modern GP/OMM overlay for the authenticated local desktop only."""
from __future__ import annotations

import csv
import io
import time
from datetime import datetime, timedelta, timezone
from threading import Lock

from ..models import (
    ArtificialSatellite, DataQualityBadge, SatelliteLayerResponse, SatelliteOrbitTrack,
    SatelliteOrbitTrackPoint, SatelliteOrbitTrackResponse, SourceRecord, SourceTier,
    Vector3Kilometers, Vector3KilometersPerSecond,
)
from .public_catalog_provider import (
    EarthMeanElements, LEGACY_SATELLITE_GROUPS, MAX_TLE_GROUP_BYTES, csv_group_url, refresh_failure,
)
from .public_catalog_service import MAX_PROPAGATION_AGE, initialize_satrec, propagate_satrec
from .satellite_layer import _normalize_groups, _orbital_period_minutes
from .satellite_owners import satcat_owner_identity

INTERVAL = timedelta(hours=2)


def parse_group(content: bytes) -> list[EarthMeanElements]:
    if len(content) > MAX_TLE_GROUP_BYTES:
        raise ValueError("CSV exceeds the group size limit.")
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    required = {field.alias for field in EarthMeanElements.model_fields.values() if field.is_required()}
    fields = reader.fieldnames or []
    if not required.issubset(fields) or len(fields) != len(set(fields)):
        raise ValueError("Unsupported GP CSV headers.")
    result, seen = [], set()
    for row in reader:
        if len(result) >= 20000 or None in row or any(value is None for value in row.values()):
            raise ValueError("Malformed or oversized GP CSV.")
        item = EarthMeanElements.model_validate(row)
        if item.norad_id in seen or not item.name or len(item.name) > 256 or any(ord(c) < 32 for c in item.name):
            raise ValueError("Invalid or duplicate GP identity.")
        # Validate dynamical fields before accepting a cache replacement.
        initialize_satrec(item)
        seen.add(item.norad_id)
        result.append(item)
    return result


class CsvSatelliteCache:
    def __init__(self, repository, provider, now=None, sleep=None):
        self.repository, self.provider = repository, provider
        self.now = now or (lambda: datetime.now(timezone.utc))
        self.sleep = sleep or time.sleep
        self.lock = Lock()
        self.parsed = {}

    def _parse(self, group, content):
        previous = self.parsed.get(group)
        if previous and previous[0] == content:
            return previous[1]
        result = parse_group(content)
        self.parsed[group] = (content, result)
        return result

    def get_group(self, group):
        url = csv_group_url(group)
        with self.lock:
            cached = self.repository.get_csv_group(group)
            entries = None
            if cached:
                if cached["source_url"] != url or not cached["ingested_at_utc"]:
                    raise RuntimeError("Local CSV cache identity is invalid; review it before refreshing.")
                entries = self._parse(group, cached["content"])
                age = self.now() - datetime.fromisoformat(cached["ingested_at_utc"])
                if timedelta(0) <= age < INTERVAL:
                    return entries, cached, None
            resource = f"gp:csv-group:{group}"
            pacing = self.repository.download_status("gp-pacing").get("next_attempt_at_utc")
            if self.repository.refresh_status()["state"] == "ready" and pacing:
                delay = (datetime.fromisoformat(pacing) - self.now()).total_seconds()
                if 0 < delay <= 2:
                    self.sleep(delay)
            attempt = self.repository.claim_download(resource, self.now(), INTERVAL)
            reason = "Satellite refresh stopped, busy or cooling down; last good cache retained."
            if attempt:
                try:
                    download = self.provider.fetch_csv_group(group)
                    if download.source_url != url:
                        raise ValueError("Unexpected GP CSV source.")
                    fresh = self._parse(group, download.content)
                    self.repository.put_csv_group(group, download, self.now(), attempt)
                    return fresh, self.repository.get_csv_group(group), None
                except Exception as exc:
                    code, detail, status = refresh_failure(exc)
                    reason = f"Satellite CSV refresh stopped: {detail} No automatic retry; review required."
                    self.repository.record_failure(resource, attempt, self.now(), reason, code, status)
            if entries is not None:
                return entries, cached, reason
            raise RuntimeError(reason)


class DesktopSatelliteService:
    def __init__(self, cache: CsvSatelliteCache):
        self.cache = cache

    def entries(self, groups, limit):
        buckets, warnings = {}, []
        for group in _normalize_groups(groups):
            try:
                items, metadata, warning = self.cache.get_group(group)
                buckets[group] = [(item, metadata) for item in items]
                if warning:
                    warnings.append(warning)
            except RuntimeError as exc:
                warnings.append(str(exc))
                break
        selected, seen = [], set()
        # Round-robin keeps large GEO groups from crowding out stations/science.
        for index in range(max((len(items) for items in buckets.values()), default=0)):
            for group, items in buckets.items():
                if index >= len(items):
                    continue
                item, metadata = items[index]
                if item.norad_id in seen:
                    continue
                seen.add(item.norad_id)
                if abs(self.cache.now() - item.epoch) > MAX_PROPAGATION_AGE:
                    continue
                selected.append((item, group, metadata))
                if len(selected) >= min(240, max(1, limit)):
                    return selected, warnings
        if not selected and not warnings:
            warnings.append("No usable public GP elements within the seven-day display limit. No positions invented.")
        return selected, warnings

    @staticmethod
    def source(item, group, metadata):
        note = (
            f"Public CelesTrak CSV/OMM propagated locally with SGP4/WGS-72, not measured live. "
            f"Earth-centered TEME; km and km/s. Element epoch: {item.epoch.isoformat()}. "
            f"Last local ingestion: {metadata['ingested_at_utc']}. Source update: "
            f"{metadata['source_updated_at_utc'] or 'unavailable'}. "
            "A two-hour cache is not an accuracy guarantee. Elements over seven days from evaluation "
            "are not displayed. Positions are evaluated when this layer is loaded, independently of "
            "the planetary clock. Ownership, when available, comes only from locally cached SATCAT."
        )
        return SourceRecord(source_id="celestrak-csv-omm-sgp4", name="CelesTrak CSV/OMM + SGP4",
            provider="CelesTrak public GP", provider_url=csv_group_url(group),
            license_name="CelesTrak public source; usage policy and attribution apply",
            tier=SourceTier.lower_precision, badge_label="CelesTrak OMM/SGP4", notes=note)

    def satellites(self, limit=144, groups=LEGACY_SATELLITE_GROUPS):
        entries, warnings = self.entries(groups, limit)
        epoch, satellites = self.cache.now(), []
        owners = self.cache.repository.satellite_owner_codes([item.norad_id for item, _, _ in entries])
        for item, group, metadata in entries:
            try:
                position, velocity = propagate_satrec(initialize_satrec(item), epoch)
            except ValueError:
                warnings.append(f"Propagation unavailable for catalog {item.norad_id}; no point invented.")
                continue
            source = self.source(item, group, metadata)
            owner = satcat_owner_identity(owners[item.norad_id]) if item.norad_id in owners else None
            satellites.append(ArtificialSatellite(
                object_id=f"sat-{item.norad_id}", catalog_id=item.norad_id, name=item.name, category=group,
                source=source, data_quality=DataQualityBadge(label=source.badge_label, tier=source.tier, summary=source.notes),
                epoch_utc=epoch, source_epoch_utc=item.epoch, last_ingested_at_utc=metadata["ingested_at_utc"],
                source_updated_at_utc=metadata["source_updated_at_utc"],
                reference_frame="Earth-centered TEME from CelesTrak CSV/OMM propagated with SGP4", origin_body="earth",
                position_km=Vector3Kilometers(x_km=position[0], y_km=position[1], z_km=position[2]),
                velocity_km_s=Vector3KilometersPerSecond(x_km_s=velocity[0], y_km_s=velocity[1], z_km_s=velocity[2]),
                owner_code=owner.code if owner else None, owner_name=owner.name if owner else None,
                owner_kind=owner.kind if owner else None, owner_flag_emoji=owner.flag_emoji if owner else None,
            ))
        return SatelliteLayerResponse(generated_at_utc=epoch, satellites=satellites, warnings=warnings[:12])

    def tracks(self, limit=72, samples=72, groups=LEGACY_SATELLITE_GROUPS):
        entries, warnings = self.entries(groups, limit)
        epoch, tracks = self.cache.now(), []
        samples = min(180, max(12, samples))
        for item, group, metadata in entries:
            sat = initialize_satrec(item)
            period = _orbital_period_minutes(sat)
            if period is None:
                continue
            points = []
            for index in range(samples + 1):
                instant = epoch + timedelta(minutes=period * (index / samples - 0.5))
                try:
                    position, _ = propagate_satrec(sat, instant)
                except ValueError:
                    continue
                points.append(SatelliteOrbitTrackPoint(epoch_utc=instant,
                    position_km=Vector3Kilometers(x_km=position[0], y_km=position[1], z_km=position[2])))
            if len(points) < 2:
                continue
            source = self.source(item, group, metadata)
            tracks.append(SatelliteOrbitTrack(object_id=f"sat-{item.norad_id}", name=item.name, category=group,
                source=source, data_quality=DataQualityBadge(label=source.badge_label, tier=source.tier, summary=source.notes),
                reference_frame="Earth-centered TEME from CelesTrak CSV/OMM propagated with SGP4",
                origin_body="earth", orbital_period_minutes=period, points=points))
        return SatelliteOrbitTrackResponse(generated_at_utc=epoch, tracks=tracks, warnings=warnings[:12])
