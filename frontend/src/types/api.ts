export type ObjectType =
  | "star"
  | "planet"
  | "moon"
  | "dwarf_planet"
  | "small_body"
  | "spacecraft"
  | "lagrange_point";

export type SourceTier = "mock" | "authoritative" | "derived" | "lower_precision";

export interface SourceRecord {
  source_id: string;
  name: string;
  provider: string;
  provider_url: string;
  license_name: string;
  tier: SourceTier;
  badge_label: string;
  notes: string;
}

export interface DataQualityBadge {
  label: string;
  tier: SourceTier;
  summary: string;
}

export type CompositionConfidence = "confirmed" | "mixed" | "suspected" | "unknown" | "not_applicable";
export type WaterIceStatus =
  | "confirmed"
  | "strong_evidence"
  | "suspected"
  | "trace"
  | "not_established"
  | "unknown"
  | "not_applicable";

export interface CompositionProfile {
  summary: string;
  confidence: CompositionConfidence;
  principal_components: string[];
  water_ice_status: WaterIceStatus;
  water_ice_summary: string;
  evidence_note: string;
  source_name: string;
  source_url: string;
}

export interface Vector3Kilometers {
  x_km: number;
  y_km: number;
  z_km: number;
}

export interface Vector3KilometersPerSecond {
  x_km_s: number;
  y_km_s: number;
  z_km_s: number;
}

export interface StateVector {
  epoch_utc: string;
  reference_frame: string;
  origin_body: string;
  position_km: Vector3Kilometers;
  velocity_km_s?: Vector3KilometersPerSecond | null;
  distance_from_sun_km?: number | null;
  distance_from_earth_km?: number | null;
  units: {
    distance: string;
    velocity: string;
    time: string;
  };
  target_definition?: string | null;
  known_limitations: string[];
  kernel_target?: KernelTargetMetadata | null;
}

export interface CatalogPlacementProvenance {
  status: "legacy_unverified";
  target_kind: "system_marker" | "star_illustration" | "planet_offset";
  coordinate_epoch_utc: string | null;
  original_retrieved_at_utc: string | null;
  reference_axes: string;
  compatibility_epoch_role: string;
  method: string;
  original_source_claim: string;
  source_urls: string[];
  proper_motion_applied: boolean;
  orbital_phase_known: boolean;
  source_record_recovered: boolean;
}

export interface CelestialObject {
  object_id: string;
  slug: string;
  name: string;
  object_type: ObjectType;
  radius_km?: number | null;
  display_color_hex: string;
  source: SourceRecord;
  data_quality: DataQualityBadge;
  composition?: CompositionProfile | null;
  catalog_placement?: CatalogPlacementProvenance | null;
  state_vector: StateVector;
  last_synced_at_utc: string;
  sort_order: number;
  reference_parent?: {object_id: string; state_vector: StateVector} | null;
  reference_only?: boolean;
  display_position_km?: Vector3Kilometers | null;
}

export interface ObjectListResponse {
  generated_at_utc: string;
  objects: CelestialObject[];
}


export interface OrbitTrailPoint {
  epoch_utc: string;
  position_km: Vector3Kilometers;
}

export interface OrbitTrail {
  object_id: string;
  name: string;
  origin_body: string;
  origin_object_id?: string | null;
  reference_frame: string;
  position_unit: string;
  computational_timescale: string;
  provider_id: string;
  model_id: string;
  precision: string;
  offline: boolean;
  requested_at_utc: string;
  window_start_utc: string;
  window_end_utc: string;
  target_definition: string;
  source: SourceRecord;
  data_quality: DataQualityBadge;
  points: OrbitTrailPoint[];
  known_limitations: string[];
  fallback_reason?: string | null;
}

export interface OrbitTrailResponse {
  requested_at_utc: string;
  generated_at_utc: string;
  trails: OrbitTrail[];
  warnings: string[];
}

export interface AsteroidBeltParticle {
  particle_id: string;
  position_km: Vector3Kilometers;
  radius_au: number;
  longitude_deg: number;
  inclination_deg: number;
  weight: number;
}

export interface AsteroidBeltLayerResponse {
  generated_at_utc: string;
  source: SourceRecord;
  data_quality: DataQualityBadge;
  reference_frame: string;
  origin_body: string;
  inner_radius_au: number;
  outer_radius_au: number;
  notes: string;
  particles: AsteroidBeltParticle[];
}

export interface SyncStatus {
  status: string;
  last_sync_started_at_utc?: string | null;
  last_sync_completed_at_utc?: string | null;
  last_successful_sync_at_utc?: string | null;
  object_count: number;
  source_count: number;
  message: string;
}

export interface SyncResponse {
  sync_status: SyncStatus;
}

export interface SimulationBodyState {
  object_id: string;
  name: string;
  object_type: ObjectType;
  source: SourceRecord;
  data_quality: DataQualityBadge;
  state_vector: StateVector;
}

export interface ArtificialSatellite {
  object_id: string;
  name: string;
  category?: string | null;
  source: SourceRecord;
  data_quality: DataQualityBadge;
  epoch_utc: string;
  reference_frame: string;
  origin_body: string;
  position_km: Vector3Kilometers;
  velocity_km_s?: Vector3KilometersPerSecond | null;
  owner_name?: string | null;
  owner_code?: string | null;
  tle_line_1: string;
  tle_line_2: string;
}

export interface SatelliteLayerResponse {
  generated_at_utc: string;
  satellites: ArtificialSatellite[];
}

export type AstronomyTimeScale = "utc" | "tai" | "tt" | "tdb";

export interface JulianDateParts<Scale extends AstronomyTimeScale> {
  part1: number;
  part2: number;
  scale: Scale;
}

export type SimulationTimeScales =
  | {
      status: "available";
      requested_utc: string;
      julian_dates: { [Scale in AstronomyTimeScale]: JulianDateParts<Scale> };
      julian_date_unit: "day";
      utc_julian_date_convention: string;
      converter_id: string;
      leap_second_source: string;
      offline: boolean;
      provisional: boolean;
      warnings: string[];
    }
  | { status: "unavailable"; warnings: string[] };

export interface SimulationStateResponse {
  requested_at_utc: string;
  generated_at_utc: string;
  julian_date_utc: number;
  time_standard: string;
  computational_timescale: string;
  provider_id: string;
  model_id: string;
  precision: string;
  offline: boolean;
  position_unit: string;
  reference_frame: string;
  origin_body: string;
  units: {
    distance: string;
    velocity: string;
    time: string;
  };
  valid_from_utc: string;
  valid_until_utc: string;
  objects: SimulationBodyState[];
  limitations: string[];
  julian_date_tt?: number | null;
  julian_date_tdb?: number | null;
  fallback_reason?: string | null;
  time_scales?: SimulationTimeScales;
  kernel?: EphemerisKernelMetadata | null;
  fallback_used?: boolean;
}

export interface KernelTargetMetadata {
  target_naif_id: number;
  target_kind: "physical_center" | "system_barycenter";
  origin_naif_id: number;
  kernel_chain: [number, number][];
}

export interface EphemerisKernelMetadata {
  name: string;
  sha256: string;
  source_url: string;
  evaluation_method: string;
  input_frame: string;
  output_frame: string;
  output_origin_naif_id: number;
  evaluation_tdb: JulianDateParts<"tdb">;
  coverage_start_jd_tdb: number;
  coverage_end_jd_tdb: number;
  coverage_end_inclusive: boolean;
  available_naif_ids: number[];
  segments: {
    center_naif_id: number;
    target_naif_id: number;
    frame_naif_id: number;
    spk_data_type: number;
    start_jd_tdb: number;
    end_jd_tdb: number;
  }[];
  time_converter_id: string;
  time_provisional: boolean;
}
