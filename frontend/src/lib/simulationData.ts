import type {
  CelestialObject,
  OrbitTrail,
  SimulationStateResponse,
  Vector3Kilometers,
} from "../types/api";
import { placeReferenceObjects } from "../../../public/assets/js/reference-positions.mjs";

export const MAJOR_TRAJECTORY_OBJECT_IDS = [
  "mercury",
  "venus",
  "earth",
  "moon",
  "mars",
  "jupiter",
  "saturn",
  "uranus",
  "neptune",
] as const;

const ZERO_VECTOR_KM: Vector3Kilometers = { x_km: 0, y_km: 0, z_km: 0 };

export function mergeCatalogWithSimulationState(
  catalogObjects: CelestialObject[],
  simulationState: SimulationStateResponse | null,
): CelestialObject[] {
  if (!simulationState) {
    return placeReferenceObjects(catalogObjects);
  }

  const liveStates = new Map(simulationState.objects.map((object) => [object.object_id, object]));
  const merged = catalogObjects.map((catalogObject) => {
    const liveState = liveStates.get(catalogObject.object_id);
    if (!liveState) {
      return catalogObject;
    }
    return {
      ...catalogObject,
      source: liveState.source,
      data_quality: liveState.data_quality,
      state_vector: liveState.state_vector,
      ...(catalogObject.reference_parent || catalogObject.reference_only
        ? {reference_parent:null, reference_only:false, display_position_km:null} : {}),
    };
  });
  return placeReferenceObjects(merged);
}

export function objectDisplayPositionKm(object: CelestialObject): Vector3Kilometers {
  return object.display_position_km ?? object.state_vector.position_km;
}

export function indexObjectPositionsKm(objects: CelestialObject[]): Map<string, Vector3Kilometers> {
  return new Map(objects.map((object) => [object.object_id, objectDisplayPositionKm(object)]));
}

export function resolveTrailOriginKm(
  trail: OrbitTrail,
  positionsByObjectId: ReadonlyMap<string, Vector3Kilometers>,
): Vector3Kilometers | null {
  if (!trail.origin_object_id) {
    return ZERO_VECTOR_KM;
  }
  return positionsByObjectId.get(trail.origin_object_id) ?? null;
}

export function formatProviderBadge(state: SimulationStateResponse | null): string {
  if (!state) {
    return "Ephemeris pending";
  }
  const mode = state.offline ? "offline" : "network";
  if (state.precision.toLowerCase().includes("approximate")) {
    return `Approximate JPL model | ${mode}`;
  }
  return `${state.model_id} | ${mode}`;
}

export function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError";
}
