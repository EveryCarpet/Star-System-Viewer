import {surfaceCoordinates} from "./workspace-model.mjs";

// Same NASA texture/display convention as the viewer, not a libration model.
export function lunarSurfaceNormal(latitudeDeg, longitudeDegEast) {
  const coordinates = surfaceCoordinates(latitudeDeg, longitudeDegEast);
  const lat = coordinates.latitude_deg * Math.PI / 180, lon = coordinates.longitude_deg_east * Math.PI / 180;
  return {x:Math.cos(lat)*Math.sin(lon), y:Math.sin(lat), z:Math.cos(lat)*Math.cos(lon)};
}
export function coordinatesFromLunarNormal(normal) {
  const length = Math.hypot(normal?.x,normal?.y,normal?.z);
  if (!Number.isFinite(length) || length <= Number.EPSILON) return null;
  return surfaceCoordinates(Math.asin(Math.max(-1,Math.min(1,normal.y/length)))*180/Math.PI,
    Math.atan2(normal.x,normal.z)*180/Math.PI);
}
export function pickLunarCoordinates(x,y,disc,inverseRotate) {
  if (!disc || ![x,y,disc.x,disc.y,disc.visualRadius].every(Number.isFinite) || disc.visualRadius <= 0) return null;
  const nx=(x-disc.x)/disc.visualRadius, ny=(disc.y-y)/disc.visualRadius;
  const squared=nx*nx+ny*ny;
  if (squared>1) return null;
  return coordinatesFromLunarNormal(inverseRotate({x:nx,y:ny,z:Math.sqrt(Math.max(0,1-squared))}));
}
