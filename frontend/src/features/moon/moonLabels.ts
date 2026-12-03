import { getAssetUrl } from "../../api/client";
import { getMoonFeatureDiameterKm, isUsableMoonFeature } from "./moonFeatureData";
import type { MoonFeature } from "./moonFeatureData";
export * from "./moonFeatureData";

const PRIORITY_TYPE_PATTERN = /mare|maria|oceanus|sinus|lacus|palus|planitia|basin|crater|mons|montes|vallis|valles|catena|rima/i;
const LANDING_RELEVANT_PATTERN = /apollo|tranquillitatis|imbrium|orientale|tycho|copernicus|kepler/i;

export async function loadMoonFeatures(
  url = getAssetUrl("/assets/moon/labels/moon_iau_features.geojson"), signal?: AbortSignal,
): Promise<MoonFeature[]> {
  const response = await fetch(url, { signal });
  if (!response.ok) throw new Error(`Official lunar labels unavailable (HTTP ${response.status}).`);
  const payload = await response.json();
  if (!payload || payload.type !== "FeatureCollection" || !Array.isArray(payload.features)) {
    throw new Error("The lunar label file is not a GeoJSON FeatureCollection. Run the Moon asset preparation script.");
  }
  return payload.features.filter(isUsableMoonFeature);
}

export function isPriorityMoonFeature(feature: MoonFeature): boolean {
  return PRIORITY_TYPE_PATTERN.test(feature.properties?.type || "")
    || LANDING_RELEVANT_PATTERN.test(feature.properties?.name || feature.properties?.clean_name || "");
}

export function moonLabelMinimumDiameterKm(cameraDistanceToMoon: number, moonRadiusUnits: number): number {
  const apparentRadius = moonRadiusUnits / Math.max(cameraDistanceToMoon, 0.001);
  if (apparentRadius < 0.018) return Number.POSITIVE_INFINITY;
  if (apparentRadius < 0.035) return 900;
  if (apparentRadius < 0.07) return 350;
  if (apparentRadius < 0.13) return 110;
  if (apparentRadius < 0.25) return 35;
  if (apparentRadius < 0.45) return 12;
  return 0;
}

export function selectMoonLabelsForCamera(
  features: MoonFeature[], cameraDistanceToMoon: number, moonRadiusUnits: number,
): MoonFeature[] {
  const minimumDiameter = moonLabelMinimumDiameterKm(cameraDistanceToMoon, moonRadiusUnits);
  if (!Number.isFinite(minimumDiameter)) return [];
  const limit = minimumDiameter > 500 ? 20 : minimumDiameter > 150 ? 45 : minimumDiameter > 25 ? 110 : 220;
  return features.filter((feature) => isPriorityMoonFeature(feature) && getMoonFeatureDiameterKm(feature) >= minimumDiameter)
    .sort((left, right) => getMoonFeatureDiameterKm(right) - getMoonFeatureDiameterKm(left)).slice(0, limit);
}
