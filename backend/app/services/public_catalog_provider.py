"""Public catalog metadata and Earth GP are separate from planetary ephemerides."""
from __future__ import annotations

import csv
import gzip
import io
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Protocol
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from pydantic import BaseModel, ConfigDict, Field, field_validator

SATCAT_URL = "https://celestrak.org/pub/satcat.csv"
SATCAT_DIRECTORY_URL = "https://celestrak.org/satcat/jsonDir.php"
GP_URL = "https://celestrak.org/NORAD/elements/gp.php"
PROVIDER_ID = "celestrak-public"
MAX_CATALOG_BYTES = 32 * 1024 * 1024
MAX_DIRECTORY_BYTES = 64 * 1024
LEGACY_SATELLITE_GROUPS = ("stations", "visual", "weather", "gps-ops", "geo", "science")
MAX_TLE_GROUP_BYTES = 4 * 1024 * 1024


def tle_group_url(group: str) -> str:
    if group not in LEGACY_SATELLITE_GROUPS:
        raise ValueError("Unsupported legacy satellite group.")
    return f"{GP_URL}?GROUP={group}&FORMAT=TLE"


def csv_group_url(group: str) -> str:
    if group not in LEGACY_SATELLITE_GROUPS:
        raise ValueError("Unsupported satellite group.")
    return f"{GP_URL}?GROUP={group}&FORMAT=CSV"


def catalog_id(value: object) -> str:
    text = str(value).strip()
    if not text.isascii() or not text.isdecimal() or len(text) > 24 or int(text) < 1:
        raise ValueError("A catalog identifier must be a positive decimal identifier.")
    return str(int(text))


class CatalogRecord(BaseModel):
    catalog_id: str
    name: str
    international_designator: str | None = None
    object_type: str
    activity: str
    ops_status_code: str | None = None
    owner_code: str | None = None
    orbit_center: str | None = None
    orbit_type: str | None = None
    data_status_code: str | None = None
    decay_date: str | None = None
    raw_fields: dict[str, str | None]

    @field_validator("catalog_id", mode="before")
    @classmethod
    def normalize_id(cls, value):
        return catalog_id(value)


class EarthMeanElements(BaseModel):
    """CelesTrak OMM-keyword JSON, explicitly Earth / TEME / UTC / SGP4."""

    model_config = ConfigDict(populate_by_name=True, allow_inf_nan=False)
    norad_id: str = Field(alias="NORAD_CAT_ID")
    name: str = Field(default="", alias="OBJECT_NAME")
    designator: str = Field(default="", alias="OBJECT_ID")
    epoch: datetime = Field(alias="EPOCH")
    mean_motion: float = Field(alias="MEAN_MOTION", gt=0)
    eccentricity: float = Field(alias="ECCENTRICITY", ge=0, lt=1)
    inclination: float = Field(alias="INCLINATION", ge=0, le=180)
    node: float = Field(alias="RA_OF_ASC_NODE", ge=0, lt=360)
    pericenter: float = Field(alias="ARG_OF_PERICENTER", ge=0, lt=360)
    anomaly: float = Field(alias="MEAN_ANOMALY", ge=0, lt=360)
    bstar: float = Field(alias="BSTAR")
    motion_dot: float = Field(alias="MEAN_MOTION_DOT")
    motion_ddot: float = Field(alias="MEAN_MOTION_DDOT")
    element_set: int = Field(alias="ELEMENT_SET_NO", ge=0)
    revolution: int = Field(alias="REV_AT_EPOCH", ge=0)
    ephemeris_type: int = Field(alias="EPHEMERIS_TYPE")
    classification: str = Field(alias="CLASSIFICATION_TYPE")
    center: str = Field(default="EARTH", alias="CENTER_NAME")
    frame: str = Field(default="TEME", alias="REF_FRAME")
    time_system: str = Field(default="UTC", alias="TIME_SYSTEM")
    theory: str = Field(default="SGP4", alias="MEAN_ELEMENT_THEORY")

    @field_validator("norad_id", mode="before")
    @classmethod
    def normalize_id(cls, value):
        return catalog_id(value)

    @field_validator("epoch")
    @classmethod
    def epoch_utc(cls, value):
        # CelesTrak explicitly defines its offset-less OMM EPOCH as UTC.
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)

    @field_validator("center", "frame", "time_system", "theory")
    @classmethod
    def supported_conventions(cls, value, info):
        expected = {"center": "EARTH", "frame": "TEME", "time_system": "UTC", "theory": "SGP4"}
        if value != expected[info.field_name]:
            raise ValueError(f"Unsupported {info.field_name}: {value}; expected {expected[info.field_name]}")
        return value


@dataclass(frozen=True)
class PublicDownload:
    content: bytes
    source_url: str
    source_updated_at_utc: datetime | None


@dataclass(frozen=True)
class CatalogRevision:
    source_updated_at_utc: datetime
    size_bytes: int


class CatalogProvider(Protocol):
    def fetch_catalog_revision(self) -> CatalogRevision: ...
    def fetch_catalog(self) -> PublicDownload: ...


class EarthElementsProvider(Protocol):
    def fetch_elements(self, identifier: str) -> PublicDownload: ...


class LegacySatelliteProvider(Protocol):
    def fetch_tle_group(self, group: str) -> PublicDownload: ...


class PublicSourceError(Exception):
    """Bounded diagnostic without remote HTML, redirect URLs or response headers."""

    def __init__(self, status: int):
        self.http_status = status
        super().__init__(f"Source returned HTTP {status}; only HTTP 200 is accepted. Redirects are not followed.")


class RefuseRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def refresh_failure(exc: Exception) -> tuple[str, str, int | None]:
    if isinstance(exc, PublicSourceError):
        return "http_status", str(exc), exc.http_status
    if isinstance(exc, OSError):
        return "network", "Network request failed; source may be offline.", None
    if isinstance(exc, ValueError):
        return "invalid_response", "Source response failed validation.", None
    return "ingestion", "Local ingestion failed; inspect the cache and application before resuming.", None


class CelesTrakPublicProvider:
    def _download(self, url: str, max_bytes: int = MAX_CATALOG_BYTES, *, compressed: bool = False) -> PublicDownload:
        headers = {"User-Agent": "Star-System-Viewer/0.1 (local public catalog cache)"}
        if compressed:
            headers["Accept-Encoding"] = "gzip"
        request = Request(url, headers=headers)
        # Do not install a global opener: other providers have independent policies.
        # CelesTrak requires stopping on ANY non-200, including redirects and 2xx.
        try:
            response = build_opener(RefuseRedirects()).open(request, timeout=45)
        except HTTPError as exc:
            status = exc.code
            exc.close()
            raise PublicSourceError(status) from None
        with response:
            if response.status != 200:
                raise PublicSourceError(response.status)
            # Bound memory and reject unexpected/hostile payloads before parsing.
            encoding = response.headers.get("Content-Encoding", "").lower()
            if encoding not in {"", "identity", "gzip"}:
                raise ValueError("Unsupported source compression.")
            if encoding == "gzip":
                with gzip.GzipFile(fileobj=response) as stream:
                    content = stream.read(max_bytes + 1)
            else:
                content = response.read(max_bytes + 1)
            if len(content) > max_bytes:
                raise ValueError("Public source response exceeds its safety limit.")
            modified = response.headers.get("Last-Modified")
            updated = parsedate_to_datetime(modified).astimezone(timezone.utc) if modified else None
            return PublicDownload(content, url, updated)

    def fetch_catalog_revision(self) -> CatalogRevision:
        return parse_catalog_revision(self._download(SATCAT_DIRECTORY_URL, MAX_DIRECTORY_BYTES).content)

    def fetch_catalog(self) -> PublicDownload:
        return self._download(SATCAT_URL)

    def fetch_elements(self, identifier: str) -> PublicDownload:
        return self._download(f"{GP_URL}?CATNR={catalog_id(identifier)}&FORMAT=JSON")

    def fetch_tle_group(self, group: str) -> PublicDownload:
        return self._download(tle_group_url(group), MAX_TLE_GROUP_BYTES)

    def fetch_csv_group(self, group: str) -> PublicDownload:
        return self._download(csv_group_url(group), MAX_TLE_GROUP_BYTES, compressed=True)


def parse_catalog_revision(content: bytes) -> CatalogRevision:
    """Accept the documented directory's one exact filename, never a remote URL."""
    if len(content) > MAX_DIRECTORY_BYTES:
        raise ValueError("SATCAT directory exceeds its safety limit.")

    def unique_fields(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate SATCAT directory field.")
            result[key] = value
        return result

    def invalid_number(value):
        raise ValueError("Non-finite SATCAT directory number.")

    rows = json.loads(content, object_pairs_hook=unique_fields, parse_constant=invalid_number)
    if not isinstance(rows, list) or not 1 <= len(rows) <= 128 or not all(isinstance(row, dict) for row in rows):
        raise ValueError("Expected a bounded SATCAT directory array.")
    matches = [row for row in rows if row.get("FILE_NAME") == "satcat.csv"]
    if len(matches) != 1:
        raise ValueError("SATCAT directory must identify satcat.csv exactly once.")
    row = matches[0]
    size = row.get("FILE_SIZE")
    stamp = row.get("FILE_MTIME")
    if type(size) is not int or not 0 < size <= MAX_CATALOG_BYTES:
        raise ValueError("Invalid SATCAT directory file size.")
    # CelesTrak's directory explicitly writes UTC, unlike an ambiguous local date.
    if not isinstance(stamp, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} UTC", stamp):
        raise ValueError("Invalid SATCAT directory UTC timestamp.")
    epoch = datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S UTC").replace(tzinfo=timezone.utc)
    return CatalogRevision(epoch, size)


def validate_catalog_revision(download: PublicDownload, revision: CatalogRevision) -> None:
    # A changing/stale directory, truncated file or missing validator must not
    # trigger a second download or replace the last successfully ingested catalog.
    if (download.source_url != SATCAT_URL or len(download.content) != revision.size_bytes
            or download.source_updated_at_utc != revision.source_updated_at_utc):
        raise ValueError("SATCAT file does not match its advertised revision; operator review required.")


def parse_catalog(content: bytes) -> list[CatalogRecord]:
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    required = {"NORAD_CAT_ID", "OBJECT_NAME", "OBJECT_TYPE", "OPS_STATUS_CODE", "ORBIT_CENTER"}
    if not required.issubset(reader.fieldnames or []):
        raise ValueError("SATCAT response is not the documented CSV catalog.")
    records = {}
    for row in reader:
        if None in row:
            raise ValueError("Malformed SATCAT CSV row; previous snapshot retained.")
        raw = {key: (value.strip() or None) if value is not None else None for key, value in row.items()}
        identifier = catalog_id(raw["NORAD_CAT_ID"])
        ops = raw.get("OPS_STATUS_CODE")
        kind = {"PAY": "spacecraft", "R/B": "rocket_body", "DEB": "debris"}.get(raw["OBJECT_TYPE"], "unknown")
        activity = "not_applicable" if kind != "spacecraft" else (
            "active" if ops in {"+", "P", "B", "S", "X"} else "inactive" if ops == "-" else "unknown"
        )
        if raw.get("DECAY_DATE") or ops == "D":
            activity = "decayed"
        if identifier in records:
            raise ValueError(f"Duplicate SATCAT identifier {identifier}; previous snapshot retained.")
        records[identifier] = CatalogRecord(
            catalog_id=identifier, name=raw.get("OBJECT_NAME") or f"Catalog {identifier}",
            international_designator=raw.get("OBJECT_ID"), object_type=kind, activity=activity,
            ops_status_code=ops, owner_code=raw.get("OWNER"), orbit_center=raw.get("ORBIT_CENTER"),
            orbit_type=raw.get("ORBIT_TYPE"), data_status_code=raw.get("DATA_STATUS_CODE"),
            decay_date=raw.get("DECAY_DATE"), raw_fields=raw,
        )
    if not records:
        raise ValueError("Empty SATCAT response; previous snapshot retained.")
    return list(records.values())


def parse_elements(content: bytes, identifier: str) -> EarthMeanElements | None:
    if content.strip() == b"No GP data found":
        return None
    rows = json.loads(content)
    if not isinstance(rows, list):
        raise ValueError("Expected a CelesTrak OMM JSON array.")
    if not rows:
        return None
    if len(rows) != 1:
        raise ValueError("Expected one element record for the requested identifier.")
    elements = EarthMeanElements.model_validate(rows[0])
    if elements.norad_id != catalog_id(identifier):
        raise ValueError("Orbital elements belong to a different catalog object.")
    return elements
