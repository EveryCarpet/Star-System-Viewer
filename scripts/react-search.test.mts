import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { searchCandidates } from "../public/assets/js/universal-search.mjs";
import { buildSearchIndex } from "../frontend/src/features/search/searchData.ts";
import { isUsableMoonFeature } from "../frontend/src/features/moon/moonFeatureData.ts";
import type { MoonFeature } from "../frontend/src/features/moon/moonFeatureData.ts";
import type { CelestialObject, ArtificialSatellite } from "../frontend/src/types/api.ts";
import { bodyFocusPose, lunarFocusPose } from "../frontend/src/features/search/cameraNavigation.ts";
import { lunarLatLonToVector3, textureUFromEastLongitude } from "../frontend/src/features/moon/lunarCoordinates.ts";
import * as THREE from "../frontend/node_modules/three/build/three.module.js";

const official: MoonFeature[] = JSON.parse(readFileSync(new URL(
  "../public/assets/moon/labels/moon_iau_features.geojson", import.meta.url), "utf8")).features;
const bodies = ["earth", "moon", "neptune"].map((id, sort_order) => ({
  object_id: id, name: id[0].toUpperCase() + id.slice(1), object_type: "planet", sort_order,
})) as CelestialObject[];
const satellite = {
  object_id: "sat-25544", name: "ISS (ZARYA)", position_km: { x_km: 1, y_km: 2, z_km: 3 },
} as ArtificialSatellite;

test("one search finds catalog bodies, adopted lunar names including tiny sites, and loaded satellites", () => {
  const index = buildSearchIndex(bodies, official, [satellite]);
  assert.equal(searchCandidates(index, "Ear")[0].name, "Earth");
  assert.equal(searchCandidates(index, "Mare Tranquillitatis")[0].kind, "lunar-feature");
  assert.equal(searchCandidates(index, "Statio Tranquillitatis")[0].name, "Statio Tranquillitatis");
  assert.equal(searchCandidates(index, "25544")[0].kind, "satellite");
  assert.equal(searchCandidates(index, "Nept")[0].name, "Neptune");
});

test("major bodies are searchable in all six languages without changing canonical records", () => {
  const before = structuredClone(bodies);
  const index = buildSearchIndex(bodies, official, [satellite]);
  for (const query of ["Earth", "الأرض", "地球", "Terre", "Земля", "Tierra"]) {
    const result = searchCandidates(index, query)[0];
    assert.equal(result.id, "object:earth");
    assert.equal(result.name, "Earth");
  }
  assert.deepEqual(bodies, before);
  assert.equal(searchCandidates(index, "Mare Tranquillitatis")[0].name, "Mare Tranquillitatis");
  assert.equal(searchCandidates(index, "25544")[0].name, "ISS (ZARYA)");
});

test("unavailable data preserves body search and malformed/non-adopted lunar records cannot navigate", () => {
  assert.equal(searchCandidates(buildSearchIndex(bodies, [], []), "Ear")[0].name, "Earth");
  assert.equal(isUsableMoonFeature(null), false);
  const mare = official.find(feature => feature.properties?.name === "Mare Tranquillitatis")!;
  const invalid = { ...mare, properties: { ...mare.properties, lat_planetocentric: 91 } };
  const unapproved = { ...mare, properties: { ...mare.properties, approval_status: "Dropped" } };
  assert.equal(buildSearchIndex(bodies, [invalid, unapproved], []).filter(entry => entry.kind === "lunar-feature").length, 0);
  assert.equal(buildSearchIndex([], [mare], []).length, 0, "No lunar navigation without a Moon body");
});

test("lunar focus centers near side, far side and pole without invalid camera orientation", () => {
  for (const coordinate of [{latPlanetocentric:8.3487,lonEast:30.8346},
    {latPlanetocentric:0,lonEast:180},{latPlanetocentric:90,lonEast:0}]) {
    const normal = lunarLatLonToVector3(coordinate, 1);
    const center = new THREE.Vector3(15, 3, -8);
    const pose = lunarFocusPose(center, 0.25, normal, 0.02, 46, 0.7);
    const camera = new THREE.PerspectiveCamera(46, 0.7, 0.001, 1000);
    camera.position.copy(pose.position); camera.up.copy(pose.up); camera.lookAt(pose.target); camera.updateMatrixWorld();
    const projection = center.clone().addScaledVector(normal, 0.25).project(camera);
    assert.ok(Math.abs(projection.x) < 1e-10 && Math.abs(projection.y) < 1e-10);
    assert.ok(projection.z > -1 && projection.z < 1, "Selected surface is inside clipping planes");
    assert.ok(pose.position.distanceTo(center) > 0.25, "Camera remains outside Moon");
  }
});

test("body framing fits even a narrow portrait viewport", () => {
  const pose = bodyFocusPose(new THREE.Vector3(), 1, new THREE.Vector3(0, 0, 1), 46, 0.4);
  const camera = new THREE.PerspectiveCamera(46, 0.4, 0.01, 1000);
  camera.position.copy(pose.position); camera.up.copy(pose.up); camera.lookAt(pose.target); camera.updateMatrixWorld();
  for (const point of [new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 1, 0)]) {
    const projected = point.project(camera);
    assert.ok(Math.abs(projected.x) < 1 && Math.abs(projected.y) < 1);
  }
});

test("Moon texture UV and labels agree after the sphere's longitude rotation", () => {
  for (const lon of [0, 90, 180, 270]) {
    const phi = textureUFromEastLongitude(lon) * Math.PI * 2;
    const spherePoint = new THREE.Vector3(-Math.cos(phi), 0, Math.sin(phi));
    spherePoint.applyAxisAngle(new THREE.Vector3(0, 1, 0), -Math.PI / 2);
    assert.ok(spherePoint.distanceTo(lunarLatLonToVector3({latPlanetocentric:0,lonEast:lon},1)) < 1e-12);
  }
});
