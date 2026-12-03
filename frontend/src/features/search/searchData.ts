import { normalizeSearchText } from "../../../../public/assets/js/universal-search.mjs";
import {bodySearchNames} from "../../../../public/assets/js/i18n.mjs";
import {
  getMoonFeatureDiameterKm, getMoonFeatureName, isAdoptedMoonFeature,
  isUsableMoonFeature, moonFeatureId,
} from "../moon/moonFeatureData.ts";
import type { MoonFeature } from "../moon/moonFeatureData";
import type { ArtificialSatellite, CelestialObject } from "../../types/api";

interface SearchEntry {
  id: string;
  name: string;
  meta: string;
  searchText: string;
  kindPriority: number;
  secondarySort: number;
  normalizedName?: string;
  normalizedSearchText?: string;
}

export type SearchResult = SearchEntry & (
  | { kind: "object"; objectId: string }
  | { kind: "lunar-feature"; feature: MoonFeature }
  | { kind: "satellite"; satellite: ArtificialSatellite }
);

export interface FocusRequest {
  sequence: number;
  result: SearchResult;
}

export function buildSearchIndex(
  objects: CelestialObject[], features: MoonFeature[], satellites: ArtificialSatellite[],
): SearchResult[] {
  const result: SearchResult[] = objects.map((object) => ({
    kind: "object", id: `object:${object.object_id}`, objectId: object.object_id,
    name: object.name, meta: object.object_type.replaceAll("_", " "),
    searchText: `${bodySearchNames(object.object_id, object.name)} ${object.object_id} ${object.object_type}`,
    kindPriority: 0, secondarySort: object.sort_order,
  }));
  if (objects.some((object) => object.object_id === "moon")) {
    for (const feature of features) {
      if (!isUsableMoonFeature(feature) || !isAdoptedMoonFeature(feature)) continue;
      result.push({
        kind: "lunar-feature", id: moonFeatureId(feature), feature,
        name: getMoonFeatureName(feature),
        meta: `Moon | ${feature.properties?.type || "Feature"} | ${getMoonFeatureDiameterKm(feature).toFixed(1)} km`,
        searchText: `${getMoonFeatureName(feature)} ${feature.properties?.type || ""} ${feature.properties?.origin || ""} Moon lunar feature`,
        kindPriority: 1, secondarySort: -getMoonFeatureDiameterKm(feature),
      });
    }
  }
  for (const satellite of satellites) {
    const vector = satellite.position_km;
    if (!vector || !Object.values(vector).every(Number.isFinite)) continue;
    result.push({
      kind: "satellite", id: `satellite:${satellite.object_id}`, satellite,
      name: satellite.name, meta: `Earth satellite | ${satellite.category || "CelesTrak"}`,
      searchText: `${satellite.name} ${satellite.object_id} ${satellite.category || ""} ${satellite.owner_name || ""} Earth artificial satellite`,
      kindPriority: 2, secondarySort: 0,
    });
  }
  return result.map((entry) => ({ ...entry,
    normalizedName: normalizeSearchText(entry.name),
    normalizedSearchText: normalizeSearchText(entry.searchText),
  }));
}
