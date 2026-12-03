import type {
  AsteroidBeltLayerResponse,
  CelestialObject,
  ObjectListResponse,
  OrbitTrailResponse,
  SimulationStateResponse,
  SyncResponse,
  SyncStatus,
  SatelliteLayerResponse,
} from "../types/api";

const browserApiBaseUrl = `${window.location.protocol}//${window.location.hostname}:8000`;

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || browserApiBaseUrl;

export function getAssetUrl(path: string): string {
  return `${API_BASE_URL}${path}`;
}

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
    },
    ...init,
  });

  if (!response.ok) {
    throw new Error(`API request failed with status ${response.status}`);
  }

  return (await response.json()) as T;
}

export async function getObjects(): Promise<ObjectListResponse> {
  return fetchJson<ObjectListResponse>("/api/objects");
}

export async function getSatellites(signal?: AbortSignal): Promise<SatelliteLayerResponse> {
  return fetchJson<SatelliteLayerResponse>("/api/satellites?limit=144", { signal });
}

export async function getObject(objectId: string): Promise<CelestialObject> {
  return fetchJson<CelestialObject>(`/api/objects/${objectId}`);
}

export async function getSimulationState(
  atUtc: string,
  signal?: AbortSignal,
): Promise<SimulationStateResponse> {
  return fetchJson<SimulationStateResponse>(
    `/api/simulation/state?at_utc=${encodeURIComponent(atUtc)}`,
    { signal },
  );
}

export async function getOrbitTrails(
  objectIds: string[],
  atUtc: string,
  signal?: AbortSignal,
): Promise<OrbitTrailResponse> {
  const query = new URLSearchParams({
    objects: objectIds.join(","),
    at_utc: atUtc,
  });
  return fetchJson<OrbitTrailResponse>("/api/orbits?" + query, { signal });
}
export async function getAsteroidBelt(particles = 720): Promise<AsteroidBeltLayerResponse> {
  return fetchJson<AsteroidBeltLayerResponse>(`/api/asteroid-belt?particles=${particles}`);
}

export async function getSyncStatus(): Promise<SyncStatus> {
  return fetchJson<SyncStatus>("/api/sync/status");
}

export async function triggerSync(): Promise<SyncResponse> {
  return fetchJson<SyncResponse>("/api/sync", {
    method: "POST",
    body: JSON.stringify({}),
  });
}


