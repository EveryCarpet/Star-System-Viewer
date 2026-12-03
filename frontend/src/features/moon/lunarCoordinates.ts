import * as THREE from "three";

export interface LunarCoordinateOptions {
  longitudeOffsetDegrees?: number;
  flipEastLongitude?: boolean;
}

export interface LunarSurfaceCoordinate {
  latPlanetocentric: number;
  lonEast: number;
}

export const MOON_TEXTURE_ORIENTATION_NOTE =
  "First-pass lunar coordinates assume a spherical Moon, planetocentric latitude, and east-positive longitude. NASA SVS Moon Kit color maps are equirectangular and centered on 0 degrees longitude; adjust longitudeOffsetDegrees or flipEastLongitude if texture orientation is corrected later.";

export function normalizeLongitude180(lonEast: number): number {
  return ((((lonEast + 180) % 360) + 360) % 360) - 180;
}

export function normalizeLongitude360(lonEast: number): number {
  return (((lonEast % 360) + 360) % 360);
}

export function lunarLatLonToVector3(
  coordinate: LunarSurfaceCoordinate,
  radius: number,
  options: LunarCoordinateOptions = {},
): THREE.Vector3 {
  const longitudeOffsetDegrees = options.longitudeOffsetDegrees ?? 0;
  const eastSign = options.flipEastLongitude ? -1 : 1;
  const latRad = THREE.MathUtils.degToRad(coordinate.latPlanetocentric);
  const lonRad = THREE.MathUtils.degToRad(eastSign * normalizeLongitude180(coordinate.lonEast + longitudeOffsetDegrees));
  const cosLat = Math.cos(latRad);

  return new THREE.Vector3(
    radius * cosLat * Math.sin(lonRad),
    radius * Math.sin(latRad),
    radius * cosLat * Math.cos(lonRad),
  );
}

export function textureUFromEastLongitude(lonEast: number, longitudeOffsetDegrees = 0): number {
  return normalizeLongitude360(lonEast + longitudeOffsetDegrees + 180) / 360;
}

export function textureVFromPlanetocentricLatitude(latPlanetocentric: number): number {
  return THREE.MathUtils.clamp((90 - latPlanetocentric) / 180, 0, 1);
}
