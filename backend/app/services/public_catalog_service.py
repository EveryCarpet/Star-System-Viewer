"""On-demand public data ingestion; state evaluation itself is always offline."""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from threading import Lock

from sgp4 import omm
from sgp4.api import SGP4_ERRORS, Satrec, jday

from ..simulation_time import ensure_utc
from .public_catalog_provider import (
    CatalogProvider, EarthElementsProvider, EarthMeanElements, PROVIDER_ID,
    parse_catalog, parse_elements, refresh_failure, validate_catalog_revision,
)
from .public_catalog_repository import PublicCatalogRepository

# One lease covers both directory and optional CSV requests. Checking every
# 12 hours is deliberately stricter than CelesTrak's hourly directory maximum.
CATALOG_INTERVAL = timedelta(hours=12)
ELEMENT_INTERVAL = timedelta(hours=2)
# A visualization safety policy, NOT an accuracy guarantee for GP/SGP4.
MAX_PROPAGATION_AGE = timedelta(days=7)


def unavailable_reason(record) -> str | None:
    if record.orbit_center != "EA" or record.orbit_type != "ORB":
        return "Not an independent Earth-orbit record; this SGP4 provider does not apply."
    if record.decay_date or record.activity == "decayed":
        return "Catalog marks this object as decayed; no present-day point will be invented."
    if record.data_status_code in {"NEA", "NIE", "NCE"}:
        return f"SATCAT reports {record.data_status_code}: public elements unavailable. No trajectory is inferred."
    return None


def initialize_satrec(elements: EarthMeanElements):
    fields = elements.model_dump(by_alias=True)
    fields["EPOCH"] = elements.epoch.replace(tzinfo=None).isoformat(timespec="microseconds")
    # The compiled SGP4 implementation has legacy identifier storage limits. The
    # catalog number has NO dynamical meaning, so keep the full ID in our model
    # and use an internal sentinel only inside SGP4, never in data/API identity.
    fields["NORAD_CAT_ID"] = 1
    sat = Satrec()
    omm.initialize(sat, fields)  # Library default WGS-72, as recommended for GP.
    return sat


def propagate_satrec(sat, requested_utc: datetime):
    utc = ensure_utc(requested_utc)
    jd, fraction = jday(utc.year, utc.month, utc.day, utc.hour, utc.minute, utc.second + utc.microsecond / 1e6)
    error, position, velocity = sat.sgp4(jd, fraction)
    if error or not all(math.isfinite(value) for value in (*position, *velocity)):
        raise ValueError(SGP4_ERRORS.get(error, "Non-finite SGP4 result"))
    return list(position), list(velocity)


class PublicCatalogService:
    def __init__(self, repository: PublicCatalogRepository, catalog_provider: CatalogProvider,
                 elements_provider: EarthElementsProvider, now=None):
        self.repository = repository
        self.catalog_provider = catalog_provider
        self.elements_provider = elements_provider
        self.now = now or (lambda: datetime.now(timezone.utc))
        self._download_lock = Lock()

    def sync_catalog(self) -> dict:
        with self._download_lock:
            now = self.now()
            attempt = self.repository.claim_download("satcat", now, CATALOG_INTERVAL)
            if attempt:
                try:
                    revision = self.catalog_provider.fetch_catalog_revision()
                    if self.repository.catalog_is_current(revision, attempt):
                        self.repository.finish_unchanged_catalog(revision, self.now(), attempt)
                    else:
                        download = self.catalog_provider.fetch_catalog()
                        validate_catalog_revision(download, revision)
                        records = parse_catalog(download.content)
                        self.repository.replace_catalog(records, download, self.now(), attempt, revision)
                except Exception as exc:
                    self._stop_refresh("satcat", attempt, "Catalog", exc)
        return self.repository.status()

    def _stop_refresh(self, resource, attempt, label, exc):
        code, detail, status = refresh_failure(exc)
        message = f"{label} refresh failed; last good cache retained: {detail} Operator review required."
        self.repository.record_failure(resource, attempt, self.now(), message, code, status)

    def sync_elements(self, identifier: str) -> dict:
        record = self.repository.get_record(identifier)
        if not record:
            raise LookupError("Object is not present in the local public catalog. Sync the catalog first.")
        reason = unavailable_reason(record)
        if reason:
            return {"message": reason, "download": self.repository.download_status(f"gp:{identifier}"),
                    "refresh_guard": self.repository.refresh_status()}
        with self._download_lock:
            now = self.now()
            resource = f"gp:{identifier}"
            attempt = self.repository.claim_download(resource, now, ELEMENT_INTERVAL)
            if attempt:
                try:
                    download = self.elements_provider.fetch_elements(identifier)
                    elements = parse_elements(download.content, identifier)
                    self.repository.put_elements(identifier, elements.model_dump_json() if elements else None, download, self.now(), attempt)
                except Exception as exc:
                    self._stop_refresh(resource, attempt, "Orbital-source", exc)
        guard = self.repository.refresh_status()
        message = (guard["reason"] if guard["state"] != "ready" else
                   "Orbital cache checked. Requests are limited to once per object per two hours.")
        if not attempt and guard["state"] == "ready":
            pacing = self.repository.download_status("gp-pacing")
            if pacing.get("next_attempt_at_utc") and datetime.fromisoformat(pacing["next_attempt_at_utc"]) > now:
                message = "Please wait two seconds between orbital-source requests."
        return {"message": message, "download": self.repository.download_status(f"gp:{identifier}"),
                "refresh_guard": guard}

    def inspect(self, identifier: str, requested_utc: datetime) -> dict:
        requested_utc = ensure_utc(requested_utc)
        record = self.repository.get_record(identifier)
        if not record:
            raise LookupError("Object is not present in the local public catalog.")
        download = self.repository.download_status(f"gp:{identifier}")
        earth_orbit = record.orbit_center == "EA" and record.orbit_type == "ORB"
        result = {
            "record": record.model_dump(), "provider_id": PROVIDER_ID,
            "catalog_source": self.repository.download_status("satcat"), "orbit_source": download,
            "requested_utc": requested_utc.isoformat(), "origin": "Earth center" if earth_orbit else None,
            "reference_frame": "TEME" if earth_orbit else None,
            "position_unit": "km", "velocity_unit": "km/s", "timescale": "UTC",
            "method": "SGP4 / WGS-72 from public OMM mean elements" if earth_orbit else None,
            "source_epoch_utc": None,
            "position_km": None, "velocity_km_s": None, "track_position_km": [],
            "availability": "unavailable", "reason": unavailable_reason(record), "warnings": [],
            "precision": "Public propagated estimate; numerical digits are not measured accuracy. Covariance unavailable.",
            "earth_reference_radius_km": 6378.135,  # WGS-72; python-sgp4 Earth gravity constants.
        }
        if result["reason"]:
            return result
        cached = self.repository.get_elements(identifier)
        if not cached:
            result["reason"] = ("Source returned no public orbital elements." if download.get("ingested_at_utc")
                                else "Orbital elements have not been cached. Load public orbit to inspect this object.")
            return result
        elements = EarthMeanElements.model_validate_json(cached)
        result["source_epoch_utc"] = elements.epoch.isoformat()
        age = abs(requested_utc - elements.epoch)
        if age > MAX_PROPAGATION_AGE:
            result["reason"] = "Requested UTC is more than seven days from the element epoch; refresh or inspect near that epoch."
            return result
        if age > timedelta(days=1):
            result["warnings"].append("More than one day from the element epoch; errors may be substantial and are not quantified.")
        if download.get("error"):
            result["warnings"].append(download["error"])
        if download.get("ingested_at_utc") and self.now() - datetime.fromisoformat(download["ingested_at_utc"]) > ELEMENT_INTERVAL:
            result["warnings"].append("Using an older local cache; upstream data may have changed.")
        try:
            sat = initialize_satrec(elements)
            result["earth_reference_radius_km"] = sat.radiusearthkm
            position, velocity = propagate_satrec(sat, requested_utc)
            result.update(position_km=position, velocity_km_s=velocity, availability="propagated", reason=None)
            period = 86400 / elements.mean_motion
            result["track_start_utc"] = requested_utc.isoformat()
            result["track_step_seconds"] = period / 72
            result["orbital_period_seconds"] = period
            if age + timedelta(seconds=period) <= MAX_PROPAGATION_AGE:
                try:
                    result["track_position_km"] = [
                        propagate_satrec(sat, requested_utc + timedelta(seconds=index * period / 72))[0]
                        for index in range(73)
                    ]
                except ValueError:
                    result["warnings"].append("Trajectory sampling failed; no partial path is joined across invalid samples.")
        except (ValueError, OverflowError) as exc:
            result["reason"] = f"Local propagation unavailable: {exc}"
        return result
