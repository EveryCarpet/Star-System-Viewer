import assert from "node:assert/strict";
import test from "node:test";

import {
  formatProviderBadge,
  indexObjectPositionsKm,
  mergeCatalogWithSimulationState,
  resolveTrailOriginKm,
} from "../frontend/src/lib/simulationData.ts";
import type {
  CelestialObject,
  OrbitTrail,
  SimulationStateResponse,
} from "../frontend/src/types/api.ts";

function catalogObject(objectId: string, xKm: number): CelestialObject {
  return {
    object_id: objectId,
    slug: objectId,
    name: objectId === "earth" ? "Earth" : "Ceres",
    object_type: objectId === "earth" ? "planet" : "dwarf_planet",
    radius_km: 1,
    display_color_hex: "#ffffff",
    source: {
      source_id: "cached",
      name: "Cached source",
      provider: "JPL Horizons",
      provider_url: "https://example.test/cached",
      license_name: "Public domain",
      tier: "authoritative",
      badge_label: "Cached",
      notes: "Fixture",
    },
    data_quality: { label: "Cached", tier: "authoritative", summary: "Fixture" },
    composition: null,
    state_vector: {
      epoch_utc: "2025-01-01T00:00:00Z",
      reference_frame: "cached frame",
      origin_body: "Sun center",
      position_km: { x_km: xKm, y_km: 0, z_km: 0 },
      velocity_km_s: null,
      distance_from_sun_km: Math.abs(xKm),
      distance_from_earth_km: null,
      units: { distance: "kilometer", velocity: "kilometer per second", time: "UTC" },
      known_limitations: [],
    },
    last_synced_at_utc: "2025-01-01T00:00:00Z",
    sort_order: objectId === "earth" ? 3 : 10,
  };
}

function simulationState(): SimulationStateResponse {
  const earth = catalogObject("earth", 42);
  return {
    requested_at_utc: "2026-09-04T16:00:00Z",
    generated_at_utc: "2026-09-04T16:00:00Z",
    julian_date_utc: 2461288.1666667,
    time_standard: "TDB",
    computational_timescale: "TDB converted from requested UTC with Skyfield",
    provider_id: "jpl-development-ephemeris-local",
    model_id: "DE440s",
    precision: "high",
    offline: true,
    position_unit: "kilometer",
    reference_frame: "ECLIPJ2000",
    origin_body: "Sun center",
    units: { distance: "kilometer", velocity: "kilometer per second", time: "UTC" },
    valid_from_utc: "1849-12-26T00:00:00Z",
    valid_until_utc: "2150-01-21T23:58:50Z",
    objects: [
      {
        object_id: "earth",
        name: "Earth",
        object_type: "planet",
        source: {
          ...earth.source,
          source_id: "DE440s",
          name: "JPL Planetary and Lunar Ephemeris DE440s",
          badge_label: "JPL DE440s",
        },
        data_quality: { label: "JPL DE440s", tier: "authoritative", summary: "Local kernel" },
        state_vector: {
          ...earth.state_vector,
          epoch_utc: "2026-09-04T16:00:00Z",
          reference_frame: "ECLIPJ2000",
          position_km: { x_km: 100, y_km: 200, z_km: 300 },
        },
      },
    ],
    limitations: [],
  };
}

test("live major-body state replaces only scientific fields", () => {
  const earth = catalogObject("earth", 1);
  const ceres = catalogObject("ceres", 2);
  const merged = mergeCatalogWithSimulationState([earth, ceres], simulationState());

  assert.deepEqual(merged[0].state_vector.position_km, { x_km: 100, y_km: 200, z_km: 300 });
  assert.equal(merged[0].source.source_id, "DE440s");
  assert.equal(merged[0].radius_km, earth.radius_km);
  assert.equal(merged[0].last_synced_at_utc, earth.last_synced_at_utc);
  assert.strictEqual(merged[1], ceres);
  assert.deepEqual(earth.state_vector.position_km, { x_km: 1, y_km: 0, z_km: 0 });
});

test("Earth-relative trajectories resolve against the current Earth state", () => {
  const objects = mergeCatalogWithSimulationState(
    [catalogObject("earth", 1), catalogObject("ceres", 2)],
    simulationState(),
  );
  const positions = indexObjectPositionsKm(objects);
  const moonTrail = {
    object_id: "moon",
    origin_object_id: "earth",
    points: [],
  } as unknown as OrbitTrail;

  assert.deepEqual(resolveTrailOriginKm(moonTrail, positions), { x_km: 100, y_km: 200, z_km: 300 });
  assert.equal(resolveTrailOriginKm({ ...moonTrail, origin_object_id: "missing" }, positions), null);
  assert.deepEqual(resolveTrailOriginKm({ ...moonTrail, origin_object_id: null }, positions), {
    x_km: 0,
    y_km: 0,
    z_km: 0,
  });
});

test("provider badges distinguish local high-precision and approximate fallback states", () => {
  const highPrecision = simulationState();
  assert.equal(formatProviderBadge(highPrecision), "DE440s | offline");
  assert.equal(
    formatProviderBadge({ ...highPrecision, precision: "approximate", model_id: "JPL-approximate" }),
    "Approximate JPL model | offline",
  );
  assert.equal(formatProviderBadge(null), "Ephemeris pending");
});

test("fixed lunar reference is placed before and after clock updates without changing its science", () => {
  const earth = catalogObject("earth", 1000);
  const moon = catalogObject("moon", 15);
  moon.reference_parent = {object_id: "earth", state_vector: catalogObject("earth", 10).state_vector};
  const original = structuredClone(moon);
  const initial = mergeCatalogWithSimulationState([earth, moon], null);
  assert.deepEqual(indexObjectPositionsKm(initial).get("moon"), {x_km:1005, y_km:0, z_km:0});
  const advanced = mergeCatalogWithSimulationState([earth, moon], simulationState());
  assert.deepEqual(indexObjectPositionsKm(advanced).get("moon"), {x_km:105, y_km:200, z_km:300});
  assert.deepEqual(advanced[1].state_vector, original.state_vector);
  assert.deepEqual(advanced[1].source, original.source);
  assert.deepEqual(moon, original);
});

test("a genuine live Moon state replaces the reference, not its display offset", () => {
  const moon = catalogObject("moon", 15);
  moon.reference_parent = {object_id:"earth", state_vector:catalogObject("earth", 10).state_vector};
  const state = simulationState();
  state.objects.push({...state.objects[0], object_id:"moon", name:"Moon", object_type:"moon"});
  const result = mergeCatalogWithSimulationState([catalogObject("earth", 1), moon], state);
  assert.equal(result[1].reference_parent, null);
  assert.deepEqual(indexObjectPositionsKm(result).get("moon"), {x_km:100, y_km:200, z_km:300});
});
