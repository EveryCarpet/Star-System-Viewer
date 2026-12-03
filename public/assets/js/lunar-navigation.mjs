const RAD_TO_DEG = 180 / Math.PI;
const DEG_TO_RAD = Math.PI / 180;

function normalizeNormal(normal) {
  const x = Number(normal?.x);
  const y = Number(normal?.y);
  const z = Number(normal?.z);
  const length = Math.hypot(x, y, z);
  if (![x, y, z, length].every(Number.isFinite) || length <= Number.EPSILON) {
    return null;
  }
  return { x: x / length, y: y / length, z: z / length };
}

// The viewer applies yaw around Z, then pitch around X, then roll around Z.
// These angles rotate the chosen lunar surface normal onto camera-forward +Z.
export function cameraAnglesForLunarNormal(normal) {
  const unit = normalizeNormal(normal);
  if (!unit) return null;
  return {
    yaw: Math.atan2(unit.x, unit.y) * RAD_TO_DEG,
    pitch: Math.atan2(Math.hypot(unit.x, unit.y), unit.z) * RAD_TO_DEG,
    roll: 0,
  };
}

// Exported for deterministic tests of the same rotation convention used by the viewer.
export function rotateNormalForCamera(normal, angles) {
  const unit = normalizeNormal(normal);
  if (!unit || !angles) return null;
  const yaw = Number(angles.yaw) * DEG_TO_RAD;
  const pitch = Number(angles.pitch) * DEG_TO_RAD;
  const roll = Number(angles.roll) * DEG_TO_RAD;
  if (![yaw, pitch, roll].every(Number.isFinite)) return null;

  const x1 = unit.x * Math.cos(yaw) - unit.y * Math.sin(yaw);
  const y1 = unit.x * Math.sin(yaw) + unit.y * Math.cos(yaw);
  const y2 = y1 * Math.cos(pitch) - unit.z * Math.sin(pitch);
  const z2 = y1 * Math.sin(pitch) + unit.z * Math.cos(pitch);
  return {
    x: x1 * Math.cos(roll) - y2 * Math.sin(roll),
    y: x1 * Math.sin(roll) + y2 * Math.cos(roll),
    z: z2,
  };
}