import * as THREE from "three";

import { getAssetUrl } from "../../api/client";
import type { CelestialObject } from "../../types/api";
import { lunarLatLonToVector3 } from "./lunarCoordinates";
import {
  getMoonFeatureDiameterKm,
  getMoonFeatureLat,
  getMoonFeatureLonEast,
  getMoonFeatureName,
  isPriorityMoonFeature,
  type MoonFeature,
  selectMoonLabelsForCamera,
} from "./moonLabels";

const MOON_TEXTURE_URL = getAssetUrl("/assets/moon/textures/moon_color_8k.webp");
const MOON_LABEL_GROUP_NAME = "moon-labels";

export interface MoonMeshOptions {
  object: CelestialObject;
  radiusUnits: number;
  showSurfaceTexture: boolean;
  showLabels: boolean;
  labels: MoonFeature[];
}

export function createMoonMesh(options: MoonMeshOptions): THREE.Group {
  const group = new THREE.Group();
  group.userData.objectId = options.object.object_id;
  group.userData.isMoonGroup = true;
  group.userData.moonRadiusUnits = options.radiusUnits;
  group.userData.moonLabels = options.labels;
  group.userData.labelSelectionKey = null;

  const moonMesh = createMoonSphere(options.object, options.radiusUnits, options.showSurfaceTexture);
  group.add(moonMesh);

  const labelGroup = new THREE.Group();
  labelGroup.name = MOON_LABEL_GROUP_NAME;
  labelGroup.visible = options.showLabels;
  group.add(labelGroup);

  rebuildMoonLabelSprites(group, options.labels, options.radiusUnits);
  return group;
}

export function rebuildMoonLabelSprites(group: THREE.Group, labels: MoonFeature[], radiusUnits: number): void {
  const labelGroup = group.getObjectByName(MOON_LABEL_GROUP_NAME) as THREE.Group | undefined;
  if (!labelGroup) return;

  clearObjectChildren(labelGroup);
  const spriteCandidates = labels
    .filter((feature) => isPriorityMoonFeature(feature) && getMoonFeatureDiameterKm(feature) >= 35)
    .sort((left, right) => getMoonFeatureDiameterKm(right) - getMoonFeatureDiameterKm(left))
    .slice(0, 420);

  for (const feature of spriteCandidates) {
    const lat = getMoonFeatureLat(feature);
    const lonEast = getMoonFeatureLonEast(feature);
    const name = getMoonFeatureName(feature);
    if (lat === null || lonEast === null || !name) continue;

    const sprite = makeLabelSprite(name);
    sprite.position.copy(lunarLatLonToVector3({ latPlanetocentric: lat, lonEast }, radiusUnits * 1.018));
    sprite.userData.moonFeature = feature;
    sprite.userData.objectId = group.userData.objectId;
    labelGroup.add(sprite);
  }
}

export function setMoonLabelLayerVisible(group: THREE.Group, visible: boolean): void {
  const labelGroup = group.getObjectByName(MOON_LABEL_GROUP_NAME);
  if (labelGroup) labelGroup.visible = visible;
}

export function updateMoonLabelsForCamera(group: THREE.Group, camera: THREE.Camera, showLabels: boolean): void {
  const labelGroup = group.getObjectByName(MOON_LABEL_GROUP_NAME) as THREE.Group | undefined;
  if (!labelGroup) return;

  labelGroup.visible = showLabels;
  if (!showLabels) return;

  const labels = (group.userData.moonLabels ?? []) as MoonFeature[];
  const radiusUnits = Number(group.userData.moonRadiusUnits || 1);
  const moonWorldPosition = new THREE.Vector3();
  group.getWorldPosition(moonWorldPosition);
  const cameraDistance = camera.position.distanceTo(moonWorldPosition);
  // Membership changes only at the existing zoom thresholds, not every animation frame.
  const apparentRadius = radiusUnits / Math.max(cameraDistance, 0.001);
  const zoomKey = [0.018, 0.035, 0.07, 0.13, 0.25, 0.45].filter(value => apparentRadius >= value).length;
  if (group.userData.labelSelectionKey !== zoomKey) {
    group.userData.labelSelectionKey = zoomKey;
    group.userData.visibleLabelNames = new Set(selectMoonLabelsForCamera(labels, cameraDistance, radiusUnits).map(getMoonFeatureName));
  }
  const visibleSet = group.userData.visibleLabelNames as Set<string>;
  const towardCamera = camera.position.clone().sub(moonWorldPosition);
  const perspective = camera as THREE.PerspectiveCamera;
  const viewportHeight = Number(camera.userData.viewportHeight || 720);
  const worldUnitsPerPixelAtUnitDepth = 2 * Math.tan(THREE.MathUtils.degToRad(perspective.fov || 46) / 2) / viewportHeight;

  for (const child of labelGroup.children) {
    child.visible = visibleSet.has(getMoonFeatureName(child.userData.moonFeature))
      && child.position.dot(towardCamera) > radiusUnits * child.position.length();
    if (!child.visible) continue;
    const depth = towardCamera.distanceTo(child.position);
    const height = 18 * worldUnitsPerPixelAtUnitDepth * depth;
    child.scale.set(height * Number(child.userData.labelAspect || 4), height, 1);
  }
}

function createMoonSphere(object: CelestialObject, radiusUnits: number, showSurfaceTexture: boolean): THREE.Mesh {
  const geometry = new THREE.SphereGeometry(radiusUnits, 96, 48);
  const material = new THREE.MeshStandardMaterial({
    color: object.display_color_hex,
    roughness: 0.9,
    metalness: 0,
  });
  let disposed = false;
  material.addEventListener("dispose", () => { disposed = true; });

  if (showSurfaceTexture) {
    const loader = new THREE.TextureLoader();
    loader.load(
      MOON_TEXTURE_URL,
      (texture) => {
        if (disposed) { texture.dispose(); return; }
        texture.colorSpace = THREE.SRGBColorSpace;
        texture.wrapS = THREE.RepeatWrapping;
        texture.wrapT = THREE.ClampToEdgeWrapping;
        material.map = texture;
        material.color.set(0xffffff);
        material.needsUpdate = true;
      },
      undefined,
      () => {
        if (disposed) return;
        material.map = null;
        material.color.set(object.display_color_hex);
        material.needsUpdate = true;
      },
    );
  }

  const mesh = new THREE.Mesh(geometry, material);
  // SphereGeometry's u=0.5 is +X; the label convention puts longitude zero at +Z.
  mesh.rotation.y = -Math.PI / 2;
  mesh.userData.objectId = object.object_id;
  return mesh;
}

function makeLabelSprite(label: string): THREE.Sprite {
  const canvas = document.createElement("canvas");
  const context = canvas.getContext("2d");
  const fontSize = 34;
  const paddingX = 18;
  const paddingY = 10;

  canvas.width = 512;
  canvas.height = 96;
  if (context) {
    context.font = `${fontSize}px Times New Roman`;
    const width = Math.min(500, Math.ceil(context.measureText(label).width + paddingX * 2));
    canvas.width = width;
    canvas.height = fontSize + paddingY * 2;
    context.font = `${fontSize}px Times New Roman`;
    context.textAlign = "center";
    context.textBaseline = "middle";
    context.lineWidth = 6;
    context.strokeStyle = "rgba(0,0,0,0.82)";
    context.fillStyle = "rgba(246,248,255,0.94)";
    context.strokeText(label, canvas.width / 2, canvas.height / 2);
    context.fillText(label, canvas.width / 2, canvas.height / 2);
  }

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const material = new THREE.SpriteMaterial({
    map: texture,
    transparent: true,
    depthWrite: false,
  });
  const sprite = new THREE.Sprite(material);
  sprite.userData.labelAspect = canvas.width / canvas.height;
  sprite.center.set(0.5, -0.5);
  sprite.scale.set(canvas.width / 220, canvas.height / 220, 1);
  return sprite;
}

function clearObjectChildren(group: THREE.Group): void {
  while (group.children.length > 0) {
    const child = group.children[0];
    group.remove(child);
    disposeObject(child);
  }
}

function disposeObject(object: THREE.Object3D): void {
  object.children.slice().forEach((child) => disposeObject(child));
  const mesh = object as THREE.Mesh;
  mesh.geometry?.dispose();
  const material = mesh.material;
  if (Array.isArray(material)) {
    material.forEach(disposeMaterial);
  } else if (material) {
    disposeMaterial(material);
  }
}

function disposeMaterial(material: THREE.Material): void {
  const maybeTextured = material as THREE.Material & { map?: THREE.Texture | null };
  maybeTextured.map?.dispose();
  material.dispose();
}
