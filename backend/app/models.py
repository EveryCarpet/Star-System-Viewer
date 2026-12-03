from __future__ import annotations

from datetime import datetime
from enum import Enum
from math import isfinite
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from .services.ephemeris_provider import KernelMetadata, KernelTargetMetadata, ProviderSelectionMetadata


class ObjectType(str, Enum):
    star = "star"
    planet = "planet"
    moon = "moon"
    dwarf_planet = "dwarf_planet"
    small_body = "small_body"
    spacecraft = "spacecraft"
    lagrange_point = "lagrange_point"


class SourceTier(str, Enum):
    mock = "mock"
    authoritative = "authoritative"
    derived = "derived"
    lower_precision = "lower_precision"


class SatelliteOwnerKind(str, Enum):
    country = "country"
    joint_program = "joint_program"
    organization = "organization"
    historical_region = "historical_region"
    unknown = "unknown"


class UnitsDescriptor(BaseModel):
    distance: str = Field(default="kilometer")
    velocity: str = Field(default="kilometer per second")
    time: str = Field(default="second")


class Vector3Kilometers(BaseModel):
    x_km: float
    y_km: float
    z_km: float


class Vector3KilometersPerSecond(BaseModel):
    x_km_s: float
    y_km_s: float
    z_km_s: float


class SourceRecord(BaseModel):
    source_id: str
    name: str
    provider: str
    provider_url: str
    license_name: str
    tier: SourceTier
    badge_label: str
    notes: str


class DataQualityBadge(BaseModel):
    label: str
    tier: SourceTier
    summary: str


class CompositionConfidence(str, Enum):
    confirmed = "confirmed"
    mixed = "mixed"
    suspected = "suspected"
    unknown = "unknown"
    not_applicable = "not_applicable"


class WaterIceStatus(str, Enum):
    confirmed = "confirmed"
    strong_evidence = "strong_evidence"
    suspected = "suspected"
    trace = "trace"
    not_established = "not_established"
    unknown = "unknown"
    not_applicable = "not_applicable"


class CompositionProfile(BaseModel):
    summary: str
    confidence: CompositionConfidence
    principal_components: list[str]
    water_ice_status: WaterIceStatus
    water_ice_summary: str
    evidence_note: str
    source_name: str
    source_url: str


class StateVector(BaseModel):
    epoch_utc: datetime
    reference_frame: str
    origin_body: str
    position_km: Vector3Kilometers
    velocity_km_s: Vector3KilometersPerSecond | None = None
    distance_from_sun_km: float | None = None
    distance_from_earth_km: float | None = None
    units: UnitsDescriptor = Field(default_factory=UnitsDescriptor)
    target_definition: str | None = None
    known_limitations: list[str] = Field(default_factory=list)
    kernel_target: KernelTargetMetadata | None = None


class ReferenceParent(BaseModel):
    object_id: str
    state_vector: StateVector


class CatalogPlacementProvenance(BaseModel):
    status: Literal["legacy_unverified"] = "legacy_unverified"
    target_kind: Literal["system_marker", "star_illustration", "planet_offset"]
    coordinate_epoch_utc: datetime | None = None
    original_retrieved_at_utc: datetime | None = None
    reference_axes: str = "J2000 ecliptic axes (legacy conversion claim, not a measurement epoch)"
    compatibility_epoch_role: str = "Snapshot timestamp only; not the epoch of a stellar measurement or orbital solution"
    method: str
    original_source_claim: str
    source_urls: list[str]
    proper_motion_applied: bool = False
    orbital_phase_known: bool = False
    source_record_recovered: bool = False


class CelestialObject(BaseModel):
    object_id: str
    slug: str
    name: str
    object_type: ObjectType
    radius_km: float | None = None
    display_color_hex: str
    source: SourceRecord
    data_quality: DataQualityBadge
    composition: CompositionProfile | None = None
    state_vector: StateVector
    last_synced_at_utc: datetime
    sort_order: int = 0
    # An independent same-epoch parent anchor, never a replacement science vector.
    reference_parent: ReferenceParent | None = None
    reference_only: bool = False
    catalog_placement: CatalogPlacementProvenance | None = None

    @model_validator(mode="after")
    def coherent_reference_parent(self):
        if self.reference_parent is not None:
            parent, child = self.reference_parent.state_vector, self.state_vector
            if (self.reference_parent.object_id == self.object_id
                    or parent.epoch_utc != child.epoch_utc
                    or parent.reference_frame != child.reference_frame
                    or parent.origin_body != child.origin_body
                    or parent.units.distance != "kilometer" or child.units.distance != "kilometer"
                    or not all(isfinite(value) for vector in (parent.position_km, child.position_km)
                               for value in vector.model_dump().values())):
                raise ValueError("Reference parent must share finite coordinates, epoch, frame, origin and kilometer units.")
        return self


class ObjectListResponse(BaseModel):
    generated_at_utc: datetime
    objects: list[CelestialObject]


class SimulationBodyState(BaseModel):
    object_id: str
    name: str
    object_type: ObjectType
    source: SourceRecord
    data_quality: DataQualityBadge
    state_vector: StateVector


class JulianDatePartsMetadata(BaseModel):
    part1: float = Field(allow_inf_nan=False)
    part2: float = Field(allow_inf_nan=False)
    scale: Literal["utc", "tai", "tt", "tdb"]


class JulianDatesMetadata(BaseModel):
    utc: JulianDatePartsMetadata
    tai: JulianDatePartsMetadata
    tt: JulianDatePartsMetadata
    tdb: JulianDatePartsMetadata


class AvailableTimeScales(BaseModel):
    status: Literal["available"] = "available"
    requested_utc: datetime
    julian_dates: JulianDatesMetadata
    julian_date_unit: Literal["day"] = "day"
    utc_julian_date_convention: str
    converter_id: str
    leap_second_source: str
    offline: bool
    provisional: bool
    warnings: list[str]


class UnavailableTimeScales(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    warnings: list[str] = Field(default_factory=lambda: ["time-scale conversion unavailable"])


class SimulationStateResponse(BaseModel):
    requested_at_utc: datetime
    generated_at_utc: datetime
    julian_date_utc: float
    time_standard: str
    computational_timescale: str
    provider_id: str
    model_id: str
    precision: str
    offline: bool
    position_unit: str
    reference_frame: str
    origin_body: str
    units: UnitsDescriptor = Field(default_factory=UnitsDescriptor)
    valid_from_utc: datetime
    valid_until_utc: datetime
    objects: list[SimulationBodyState]
    limitations: list[str]
    julian_date_tt: float | None = None
    julian_date_tdb: float | None = None
    fallback_reason: str | None = None
    kernel: KernelMetadata | None = None
    fallback_used: bool = False
    selection: ProviderSelectionMetadata | None = None
    time_scales: AvailableTimeScales | UnavailableTimeScales = Field(
        default_factory=UnavailableTimeScales, discriminator="status",
    )


class OrbitTrailPoint(BaseModel):
    epoch_utc: datetime
    position_km: Vector3Kilometers


class OrbitTrail(BaseModel):
    object_id: str
    name: str
    origin_body: str
    origin_object_id: str | None = None
    reference_frame: str
    position_unit: str
    computational_timescale: str
    provider_id: str
    model_id: str
    precision: str
    offline: bool
    requested_at_utc: datetime
    window_start_utc: datetime
    window_end_utc: datetime
    target_definition: str
    source: SourceRecord
    data_quality: DataQualityBadge
    points: list[OrbitTrailPoint]
    known_limitations: list[str] = Field(default_factory=list)
    fallback_reason: str | None = None


class OrbitTrailResponse(BaseModel):
    requested_at_utc: datetime
    generated_at_utc: datetime
    trails: list[OrbitTrail]
    warnings: list[str] = Field(default_factory=list)


class SmallBodyPhysicalParameter(BaseModel):
    name: str
    title: str | None = None
    value: str
    units: str | None = None
    sigma: str | None = None
    reference: str | None = None
    description: str | None = None


class SmallBodyMetadata(BaseModel):
    object_id: str
    name: str
    source: SourceRecord
    data_quality: DataQualityBadge
    orbit_class: str | None = None
    spk_id: str | None = None
    physical_parameters: list[SmallBodyPhysicalParameter]


class SmallBodyMetadataResponse(BaseModel):
    generated_at_utc: datetime
    bodies: list[SmallBodyMetadata]


class ArtificialSatellite(BaseModel):
    object_id: str
    name: str
    category: str | None = None
    source: SourceRecord
    data_quality: DataQualityBadge
    epoch_utc: datetime
    reference_frame: str
    origin_body: str
    position_km: Vector3Kilometers
    velocity_km_s: Vector3KilometersPerSecond | None = None
    owner_code: str | None = None
    owner_name: str | None = None
    owner_kind: SatelliteOwnerKind | None = None
    owner_flag_emoji: str | None = None
    owner_source_url: str | None = None
    tle_line_1: str | None = None
    tle_line_2: str | None = None
    catalog_id: str | None = None
    source_epoch_utc: datetime | None = None
    last_ingested_at_utc: datetime | None = None
    source_updated_at_utc: datetime | None = None


class SatelliteLayerResponse(BaseModel):
    generated_at_utc: datetime
    satellites: list[ArtificialSatellite]
    warnings: list[str] = Field(default_factory=list)


class SatelliteOrbitTrackPoint(BaseModel):
    epoch_utc: datetime
    position_km: Vector3Kilometers


class SatelliteOrbitTrack(BaseModel):
    object_id: str
    name: str
    category: str | None = None
    source: SourceRecord
    data_quality: DataQualityBadge
    reference_frame: str
    origin_body: str
    orbital_period_minutes: float | None = None
    points: list[SatelliteOrbitTrackPoint]


class SatelliteOrbitTrackResponse(BaseModel):
    generated_at_utc: datetime
    tracks: list[SatelliteOrbitTrack]
    warnings: list[str] = Field(default_factory=list)



class AsteroidBeltParticle(BaseModel):
    particle_id: str
    position_km: Vector3Kilometers
    radius_au: float
    longitude_deg: float
    inclination_deg: float
    weight: float = Field(ge=0.0, le=1.0)


class AsteroidBeltLayerResponse(BaseModel):
    generated_at_utc: datetime
    source: SourceRecord
    data_quality: DataQualityBadge
    reference_frame: str
    origin_body: str
    inner_radius_au: float
    outer_radius_au: float
    notes: str
    particles: list[AsteroidBeltParticle]

class SyncStatus(BaseModel):
    status: str
    last_sync_started_at_utc: datetime | None = None
    last_sync_completed_at_utc: datetime | None = None
    last_successful_sync_at_utc: datetime | None = None
    object_count: int = 0
    source_count: int = 0
    message: str = ""


class SyncResponse(BaseModel):
    sync_status: SyncStatus
