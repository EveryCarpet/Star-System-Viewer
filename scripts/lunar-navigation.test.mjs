import assert from "node:assert/strict";
import test from "node:test";

import {
  cameraAnglesForLunarNormal,
  rotateNormalForCamera,
} from "../public/assets/js/lunar-navigation.mjs";

function lunarNormal(latDegrees, lonEastDegrees) {
  const lat = latDegrees * Math.PI / 180;
  const lon = lonEastDegrees * Math.PI / 180;
  return {
    x: Math.cos(lat) * Math.sin(lon),
    y: Math.sin(lat),
    z: Math.cos(lat) * Math.cos(lon),
  };
}

test("Mare Tranquillitatis rotates to the center of the visible lunar disc", () => {
  const normal = lunarNormal(8.3487, 30.8346);
  const angles = cameraAnglesForLunarNormal(normal);
  const rotated = rotateNormalForCamera(normal, angles);

  assert.ok(Math.abs(rotated.x) < 1e-12);
  assert.ok(Math.abs(rotated.y) < 1e-12);
  assert.ok(Math.abs(rotated.z - 1) < 1e-12);
});

test("a far-side normal can rotate to camera-forward", () => {
  const normal = { x: 0, y: 0, z: -1 };
  const angles = cameraAnglesForLunarNormal(normal);
  const rotated = rotateNormalForCamera(normal, angles);

  assert.ok(Math.abs(rotated.x) < 1e-12);
  assert.ok(Math.abs(rotated.y) < 1e-12);
  assert.ok(Math.abs(rotated.z - 1) < 1e-12);
});

test("invalid normals fail safely", () => {
  assert.equal(cameraAnglesForLunarNormal({ x: 0, y: 0, z: 0 }), null);
  assert.equal(rotateNormalForCamera({ x: 1, y: 0, z: 0 }, null), null);
});