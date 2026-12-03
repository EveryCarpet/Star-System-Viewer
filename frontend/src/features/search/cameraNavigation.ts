import * as THREE from "three";

export interface FocusPose { position: THREE.Vector3; target: THREE.Vector3; up: THREE.Vector3 }

export function bodyFocusPose(center: THREE.Vector3, radius: number, direction: THREE.Vector3,
  verticalFovDegrees: number, aspect: number): FocusPose {
  const verticalHalf = THREE.MathUtils.degToRad(verticalFovDegrees / 2);
  const halfAngle = Math.min(verticalHalf, Math.atan(Math.tan(verticalHalf) * aspect));
  const distance = radius * 1.15 / Math.sin(halfAngle);
  const normal = direction.lengthSq() > 0 ? direction.clone().normalize() : new THREE.Vector3(0, 1, 0.01).normalize();
  return { target: center.clone(), position: center.clone().addScaledVector(normal, distance), up: stableUp(normal) };
}

export function lunarFocusPose(center: THREE.Vector3, radius: number, normal: THREE.Vector3,
  featureDiameterInRadii: number, verticalFovDegrees: number, aspect: number): FocusPose {
  const half = Math.min(THREE.MathUtils.degToRad(verticalFovDegrees / 2),
    Math.atan(Math.tan(THREE.MathUtils.degToRad(verticalFovDegrees / 2)) * aspect));
  const altitude = radius * Math.min(3, Math.max(0.15, featureDiameterInRadii * 0.65 / Math.tan(half)));
  const unitNormal = normal.clone().normalize();
  return { target: center.clone().addScaledVector(unitNormal, radius),
    position: center.clone().addScaledVector(unitNormal, radius + altitude), up: stableUp(unitNormal) };
}

function stableUp(direction: THREE.Vector3): THREE.Vector3 {
  const up = Math.abs(direction.y) < 0.98 ? new THREE.Vector3(0, 1, 0) : new THREE.Vector3(0, 0, 1);
  return up.addScaledVector(direction, -up.dot(direction)).normalize();
}
