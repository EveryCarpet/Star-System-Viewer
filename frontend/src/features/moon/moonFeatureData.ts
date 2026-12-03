export interface MoonFeatureProperties {
  name?: string | null;
  clean_name?: string | null;
  type?: string | null;
  code?: string | null;
  diameter_km?: number | null;
  lat_planetocentric?: number | null;
  lon_east?: number | null;
  approval_status?: string | null;
  approval_date?: string | null;
  origin?: string | null;
  quad_name?: string | null;
  quad_code?: string | null;
  link?: string | null;
  source_authority?: string | null;
  raw?: Record<string, unknown>;
}

export interface MoonFeature {
  type: "Feature";
  geometry?: { type?: string; coordinates?: number[] } | null;
  properties?: MoonFeatureProperties | null;
}

export interface MoonFeatureCollection {
  type: "FeatureCollection";
  metadata?: Record<string, unknown>;
  features: MoonFeature[];
}

export function getMoonFeatureName(feature: MoonFeature): string {
  const value = feature.properties?.clean_name || feature.properties?.name;
  return typeof value === "string" ? value.trim() : "";
}

export function getMoonFeatureDiameterKm(feature: MoonFeature): number {
  const value = feature.properties?.diameter_km;
  return typeof value === "number" && Number.isFinite(value) && value > 0 ? value : 0;
}

export function getMoonFeatureLat(feature: MoonFeature): number | null {
  const value = feature.properties?.lat_planetocentric ?? feature.geometry?.coordinates?.[1];
  return typeof value === "number" && Number.isFinite(value) && Math.abs(value) <= 90 ? value : null;
}

export function getMoonFeatureLonEast(feature: MoonFeature): number | null {
  const value = feature.properties?.lon_east ?? feature.geometry?.coordinates?.[0];
  return typeof value === "number" && Number.isFinite(value) && value >= -180 && value <= 360 ? value : null;
}

export function isUsableMoonFeature(value: unknown): value is MoonFeature {
  if (!value || typeof value !== "object") return false;
  const feature = value as MoonFeature;
  return feature.type === "Feature" && Boolean(getMoonFeatureName(feature))
    && getMoonFeatureLat(feature) !== null && getMoonFeatureLonEast(feature) !== null;
}

export function isAdoptedMoonFeature(feature: MoonFeature): boolean {
  return feature.properties?.approval_status === "Adopted by IAU";
}

export function moonFeatureId(feature: MoonFeature): string {
  return `moon-feature:${feature.properties?.link || `${getMoonFeatureName(feature)}:${getMoonFeatureLat(feature)}:${getMoonFeatureLonEast(feature)}`}`;
}
