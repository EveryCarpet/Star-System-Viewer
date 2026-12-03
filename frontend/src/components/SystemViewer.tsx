import {t, translateMessage} from "../../../public/assets/js/i18n.mjs";
import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

import { createMoonMesh, updateMoonLabelsForCamera, type MoonFeature, lunarLatLonToVector3 } from "../features/moon/Moon";
import { getMoonFeatureLat, getMoonFeatureLonEast, getMoonFeatureDiameterKm } from "../features/moon/moonFeatureData";
import { bodyFocusPose, lunarFocusPose } from "../features/search/cameraNavigation";
import type { FocusPose } from "../features/search/cameraNavigation";
import type { FocusRequest } from "../features/search/searchData";
import { indexObjectPositionsKm, objectDisplayPositionKm, resolveTrailOriginKm } from "../lib/simulationData";
import type { CelestialObject, OrbitTrail, Vector3Kilometers } from "../types/api";

const TRUE_DISTANCE_KM_PER_UNIT = 15_000_000;
const CAMERA_START_DISTANCE = 85;
const SELECTION_HIGHLIGHT_NAME = "selection-highlight";

interface SystemViewerProps {
  objects: CelestialObject[];
  orbitTrails: OrbitTrail[];
  selectedObjectId: string | null;
  onSelectObject: (objectId: string) => void;
  showMoonSurfaceTexture: boolean;
  showMoonLabels: boolean;
  moonFeatures: MoonFeature[];
  focusRequest: FocusRequest | null;
  onResetNavigation: () => void;
}

interface SceneBody {
  object: CelestialObject;
  position: THREE.Vector3;
}

export function SystemViewer({
  objects,
  orbitTrails,
  selectedObjectId,
  onSelectObject,
  showMoonSurfaceTexture,
  showMoonLabels,
  moonFeatures,
  focusRequest,
  onResetNavigation,
}: SystemViewerProps) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const controlsRef = useRef<OrbitControls | null>(null);
  const bodiesGroupRef = useRef<THREE.Group | null>(null);
  const orbitsGroupRef = useRef<THREE.Group | null>(null);
  const bodyObjectsRef = useRef(new Map<string, THREE.Object3D>());
  const animationFrameRef = useRef<number | null>(null);
  const showMoonLabelsRef = useRef(showMoonLabels);
  const [focusMessage, setFocusMessage] = useState("");
  const [inspectionMode, setInspectionMode] = useState(false);
  const sceneRef = useRef<THREE.Scene | null>(null);
  const inspectionGroupRef = useRef<THREE.Group | null>(null);
  const savedSolarPoseRef = useRef<FocusPose | null>(null);
  const handledFocusRef = useRef<number | null>(null);
  const transitionRef = useRef<{ from: FocusPose; to: FocusPose; started: number } | null>(null);
  const trackedBodyRef = useRef<{ id: string; position: THREE.Vector3 } | null>(null);

  const sceneBodies = useMemo(() => buildSceneBodies(objects), [objects]);
  const positionsByObjectId = useMemo(() => indexObjectPositionsKm(objects), [objects]);
  const bodyAppearanceKey = useMemo(
    () =>
      objects
        .map((object) => [
          object.object_id,
          object.object_type,
          object.radius_km ?? "unknown",
          object.display_color_hex,
        ].join(":"))
        .join("|"),
    [objects],
  );
  const renderDefinitions = useMemo(() => objects, [bodyAppearanceKey]);
  const displayColorsById = useMemo(
    () => new Map(renderDefinitions.map((object) => [object.object_id, object.display_color_hex])),
    [renderDefinitions],
  );
  const positionsByObjectIdRef = useRef(positionsByObjectId);
  positionsByObjectIdRef.current = positionsByObjectId;

  useEffect(() => {
    showMoonLabelsRef.current = showMoonLabels;
  }, [showMoonLabels]);

  useEffect(() => {
    const host = hostRef.current;
    if (!host) {
      return undefined;
    }

    const scene = new THREE.Scene();
    sceneRef.current = scene;
    scene.background = new THREE.Color(0x010205);

    const camera = new THREE.PerspectiveCamera(
      46,
      Math.max(host.clientWidth, 1) / Math.max(host.clientHeight, 1),
      0.001,
      100000,
    );
    camera.position.set(0, CAMERA_START_DISTANCE, 0.001);
    camera.up.set(0, 0, 1);
    camera.lookAt(0, 0, 0);
    camera.userData.viewportHeight = Math.max(host.clientHeight, 1);

    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(Math.max(host.clientWidth, 1), Math.max(host.clientHeight, 1));
    renderer.domElement.className = "viewer-canvas";
    host.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.enablePan = true;
    controls.panSpeed = 0.85;
    controls.screenSpacePanning = true;
    controls.dampingFactor = 0.08;
    controls.minDistance = 0.015;
    controls.maxDistance = 50000;
    controls.target.set(0, 0, 0);
    controls.maxPolarAngle = Math.PI;
    controls.update();

    scene.add(new THREE.AmbientLight(0xffffff, 0.45));

    const sunLight = new THREE.PointLight(0xfff3cf, 2.2, 0, 2);
    scene.add(sunLight);

    const fillLight = new THREE.DirectionalLight(0x7f9cff, 0.35);
    fillLight.position.set(-20, 35, 24);
    scene.add(fillLight);

    const orbitsGroup = new THREE.Group();
    orbitsGroup.renderOrder = -1;
    scene.add(orbitsGroup);

    const bodiesGroup = new THREE.Group();
    scene.add(bodiesGroup);

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    let pointerStart = { x: 0, y: 0 };
    const handlePointerDown = (event: PointerEvent) => { pointerStart = { x: event.clientX, y: event.clientY }; };

    const handleResize = () => {
      const width = Math.max(host.clientWidth, 1);
      const height = Math.max(host.clientHeight, 1);
      camera.aspect = width / height;
      camera.userData.viewportHeight = height;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height);
    };

    const handleClick = (event: MouseEvent) => {
      if (inspectionGroupRef.current) return;
      if (Math.hypot(event.clientX - pointerStart.x, event.clientY - pointerStart.y) > 5) return;
      const bounds = renderer.domElement.getBoundingClientRect();
      pointer.x = ((event.clientX - bounds.left) / bounds.width) * 2 - 1;
      pointer.y = -((event.clientY - bounds.top) / bounds.height) * 2 + 1;

      raycaster.setFromCamera(pointer, camera);
      const intersections = raycaster.intersectObjects(bodiesGroup.children, true);
      const hit = intersections.find((candidate) => findObjectId(candidate.object) !== null);
      const objectId = hit ? findObjectId(hit.object) : null;
      if (objectId) {
        onSelectObject(objectId);
      }
    };

    const animate = () => {
      animationFrameRef.current = window.requestAnimationFrame(animate);
      const transition = transitionRef.current;
      if (transition) {
        const elapsed = Math.min(1, (performance.now() - transition.started) / 600);
        const fraction = elapsed * elapsed * (3 - 2 * elapsed);
        camera.position.lerpVectors(transition.from.position, transition.to.position, fraction);
        controls.target.lerpVectors(transition.from.target, transition.to.target, fraction);
        camera.up.copy(transition.to.up);
        if (elapsed === 1) transitionRef.current = null;
      }
      controls.update();
      bodiesGroup.children.forEach((child) => {
        if (child.visible && bodiesGroup.visible && child.userData.isMoonGroup) {
          updateMoonLabelsForCamera(child as THREE.Group, camera, showMoonLabelsRef.current);
        }
      });
      renderer.render(scene, camera);
    };

    renderer.domElement.addEventListener("click", handleClick);
    renderer.domElement.addEventListener("pointerdown", handlePointerDown);
    const cancelTransition = () => { transitionRef.current = null; };
    controls.addEventListener("start", cancelTransition);
    const resizeObserver = new ResizeObserver(handleResize);
    resizeObserver.observe(host);
    window.addEventListener("resize", handleResize);
    animate();

    cameraRef.current = camera;
    controlsRef.current = controls;
    bodiesGroupRef.current = bodiesGroup;
    orbitsGroupRef.current = orbitsGroup;

    return () => {
      if (animationFrameRef.current !== null) {
        window.cancelAnimationFrame(animationFrameRef.current);
      }
      renderer.domElement.removeEventListener("click", handleClick);
      renderer.domElement.removeEventListener("pointerdown", handlePointerDown);
      window.removeEventListener("resize", handleResize);
      controls.dispose();
      resizeObserver.disconnect();
      controls.removeEventListener("start", cancelTransition);
      if (inspectionGroupRef.current) clearGroup(inspectionGroupRef.current);
      inspectionGroupRef.current = null;
      clearGroup(bodiesGroup);
      clearGroup(orbitsGroup);
      renderer.dispose();
      if (host.contains(renderer.domElement)) {
        host.removeChild(renderer.domElement);
      }
      bodyObjectsRef.current.clear();
      cameraRef.current = null;
      controlsRef.current = null;
      bodiesGroupRef.current = null;
      orbitsGroupRef.current = null;
      sceneRef.current = null;
    };
  }, [onSelectObject]);

  // Rebuild expensive geometry only when appearance or Moon-layer inputs change.
  // Clock updates are handled separately by mutating the existing object positions.
  useEffect(() => {
    const group = bodiesGroupRef.current;
    if (!group) {
      return;
    }

    clearGroup(group);
    bodyObjectsRef.current.clear();

    renderDefinitions.forEach((object) => {
      const radiusUnits = getDisplayRadiusUnits(object);
      const bodyObject = object.object_id === "moon"
        ? createMoonMesh({
            object,
            radiusUnits,
            showSurfaceTexture: showMoonSurfaceTexture,
            showLabels: showMoonLabels,
            labels: moonFeatures,
          })
        : createGenericBodyMesh(object, radiusUnits);

      bodyObject.userData.objectId = object.object_id;
      const positionKm = positionsByObjectIdRef.current.get(object.object_id);
      if (positionKm) {
        bodyObject.position.copy(toThreeVector(positionKm).divideScalar(TRUE_DISTANCE_KM_PER_UNIT));
      }
      bodyObjectsRef.current.set(object.object_id, bodyObject);
      group.add(bodyObject);
    });
  }, [moonFeatures, renderDefinitions, showMoonLabels, showMoonSurfaceTexture]);

  useEffect(() => {
    const tracked = trackedBodyRef.current;
    const updated = tracked && sceneBodies.find(body => body.object.object_id === tracked.id);
    if (tracked && updated && cameraRef.current && controlsRef.current) {
      const delta = updated.position.clone().sub(tracked.position);
      cameraRef.current.position.add(delta);
      controlsRef.current.target.add(delta);
      tracked.position.copy(updated.position);
      if (transitionRef.current) {
        for (const pose of [transitionRef.current.from, transitionRef.current.to]) {
          pose.position.add(delta); pose.target.add(delta);
        }
      }
    }
    for (const { object, position } of sceneBodies) {
      bodyObjectsRef.current.get(object.object_id)?.position.copy(position);
    }
    updateOrbitLineOrigins(orbitsGroupRef.current, positionsByObjectId);
  }, [positionsByObjectId, sceneBodies]);

  useEffect(() => {
    for (const [objectId, bodyObject] of bodyObjectsRef.current) {
      const existingHighlight = bodyObject.getObjectByName(SELECTION_HIGHLIGHT_NAME);
      if (existingHighlight) {
        bodyObject.remove(existingHighlight);
        disposeObjectTree(existingHighlight);
      }
      if (objectId !== selectedObjectId) {
        continue;
      }

      const object = renderDefinitions.find((candidate) => candidate.object_id === objectId);
      if (!object) {
        continue;
      }
      const highlightGeometry = new THREE.SphereGeometry(getDisplayRadiusUnits(object) * 1.45, 16, 16);
      const highlightMaterial = new THREE.MeshBasicMaterial({
        color: 0xffffff,
        wireframe: true,
        transparent: true,
        opacity: 0.45,
      });
      const highlight = new THREE.Mesh(highlightGeometry, highlightMaterial);
      highlight.name = SELECTION_HIGHLIGHT_NAME;
      highlight.userData.objectId = objectId;
      bodyObject.add(highlight);
    }
  }, [moonFeatures, renderDefinitions, selectedObjectId, showMoonLabels, showMoonSurfaceTexture]);

  useEffect(() => {
    const group = orbitsGroupRef.current;
    if (!group) {
      return;
    }
    clearGroup(group);

    for (const trail of orbitTrails) {
      const originKm = resolveTrailOriginKm(trail, positionsByObjectIdRef.current);
      if (!originKm || trail.points.length < 2) {
        continue;
      }
      const geometry = new THREE.BufferGeometry().setFromPoints(
        trail.points.map((point) => toThreeVector(point.position_km).divideScalar(TRUE_DISTANCE_KM_PER_UNIT)),
      );
      const isSelected = trail.object_id === selectedObjectId;
      const material = new THREE.LineBasicMaterial({
        color: displayColorsById.get(trail.object_id) ?? "#8996aa",
        transparent: true,
        opacity: isSelected ? 0.92 : 0.42,
        depthWrite: false,
      });
      const line = new THREE.Line(geometry, material);
      line.userData.objectId = trail.object_id;
      line.userData.originObjectId = trail.origin_object_id ?? null;
      line.position.copy(toThreeVector(originKm).divideScalar(TRUE_DISTANCE_KM_PER_UNIT));
      line.renderOrder = isSelected ? 1 : 0;
      group.add(line);
    }
  }, [displayColorsById, orbitTrails, selectedObjectId]);

  function startFocus(pose: FocusPose) {
    const camera = cameraRef.current;
    const controls = controlsRef.current;
    if (!camera || !controls) return;
    // Flush residual OrbitControls damping before starting a navigation request.
    controls.enableDamping = false;
    controls.update();
    controls.enableDamping = true;
    camera.far = Math.max(100000, pose.position.length() * 3);
    camera.updateProjectionMatrix();
    transitionRef.current = {
      from: { position: camera.position.clone(), target: controls.target.clone(), up: camera.up.clone() },
      to: pose, started: performance.now(),
    };
  }

  function clearInspection() {
    const inspection = inspectionGroupRef.current;
    if (inspection) {
      clearGroup(inspection);
      sceneRef.current?.remove(inspection);
      inspectionGroupRef.current = null;
      const saved = savedSolarPoseRef.current;
      if (saved && cameraRef.current && controlsRef.current) {
        cameraRef.current.position.copy(saved.position);
        controlsRef.current.target.copy(saved.target);
        cameraRef.current.up.copy(saved.up);
        controlsRef.current.update();
      }
    }
    if (bodiesGroupRef.current) {
      bodiesGroupRef.current.visible = true;
      bodiesGroupRef.current.children.forEach(child => {
        child.visible = true;
        const pin = child.getObjectByName("searched-lunar-feature");
        if (pin) { child.remove(pin); disposeObjectTree(pin); }
      });
    }
    if (orbitsGroupRef.current) orbitsGroupRef.current.visible = true;
    trackedBodyRef.current = null;
    transitionRef.current = null;
    setInspectionMode(false);
    setFocusMessage("");
  }

  useEffect(() => {
    if (!focusRequest) { clearInspection(); return; }
    const camera = cameraRef.current;
    const controls = controlsRef.current;
    if (!camera || !controls) return;
    const { result, sequence } = focusRequest;
    const firstNavigation = handledFocusRef.current !== sequence;
    if (firstNavigation) clearInspection();
    const id = result.kind === "object" ? result.objectId : "moon";
    const body = bodyObjectsRef.current.get(id);
    const definition = renderDefinitions.find(object => object.object_id === id);

    if (result.kind === "satellite") {
      if (!firstNavigation) return;
      const satellite = result.satellite;
      if (!satellite.reference_frame.includes("TEME") || !satellite.origin_body.toLowerCase().includes("earth")) {
        setFocusMessage("Satellite inspection needs an Earth-centered TEME state."); return;
      }
      savedSolarPoseRef.current = { position: camera.position.clone(), target: controls.target.clone(), up: camera.up.clone() };
      const inspection = new THREE.Group();
      const earth = renderDefinitions.find(object => object.object_id === "earth");
      if (!earth?.radius_km) { setFocusMessage("Earth metadata is required for satellite inspection."); return; }
      const radius = earth.radius_km / 1000;
      inspection.add(new THREE.Mesh(new THREE.SphereGeometry(radius, 48, 32),
        new THREE.MeshBasicMaterial({ color: earth.display_color_hex, wireframe: true, transparent: true, opacity: 0.35 })));
      const target = toThreeVector(satellite.position_km).divideScalar(1000);
      const marker = new THREE.Mesh(new THREE.SphereGeometry(0.06, 12, 8), new THREE.MeshBasicMaterial({ color: "#f3ce74" }));
      marker.position.copy(target);
      inspection.add(marker);
      inspectionGroupRef.current = inspection;
      sceneRef.current?.add(inspection);
      if (bodiesGroupRef.current) bodiesGroupRef.current.visible = false;
      if (orbitsGroupRef.current) orbitsGroupRef.current.visible = false;
      setInspectionMode(true);
      setFocusMessage(`${satellite.name} | Earth-centered TEME | ${satellite.epoch_utc} | enlarged marker`);
      // A local TEME view prevents mixing satellite axes with heliocentric ecliptic coordinates.
      const pose = { target, position: target.clone().addScaledVector(target.clone().normalize(), radius * 0.9), up: new THREE.Vector3(0, 1, 0) };
      camera.position.copy(pose.position); controls.target.copy(pose.target); camera.up.copy(pose.up); controls.update();
    } else if (body && definition) {
      const radius = getDisplayRadiusUnits(definition);
      if (result.kind === "lunar-feature") {
        const lat = getMoonFeatureLat(result.feature);
        const lon = getMoonFeatureLonEast(result.feature);
        if (lat === null || lon === null) return;
        const normal = lunarLatLonToVector3({ latPlanetocentric: lat, lonEast: lon }, 1);
        if (!body.getObjectByName("searched-lunar-feature")) {
          const pin = new THREE.Mesh(new THREE.RingGeometry(radius * 0.017, radius * 0.025, 40),
            new THREE.MeshBasicMaterial({ color: "#ffe190", side: THREE.DoubleSide, depthTest: true }));
          pin.name = "searched-lunar-feature";
          pin.position.copy(normal).multiplyScalar(radius * 1.003);
          pin.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), normal);
          body.add(pin);
        }
        // The exaggerated Earth sphere would otherwise occlude a close lunar inspection.
        bodiesGroupRef.current?.children.forEach(child => { child.visible = child === body; });
        if (orbitsGroupRef.current) orbitsGroupRef.current.visible = false;
        const highlight = body.getObjectByName(SELECTION_HIGHLIGHT_NAME);
        if (highlight) highlight.visible = false;
        setFocusMessage(`${result.name} | official lunar feature | highlighted center`);
        if (firstNavigation) startFocus(lunarFocusPose(body.position, radius, normal,
          getMoonFeatureDiameterKm(result.feature) / (definition.radius_km || 1), camera.fov, camera.aspect));
      } else {
        // Suppress overlapping exaggerated markers so a moon can be inspected beside its parent.
        bodiesGroupRef.current?.children.forEach(child => {
          const other = renderDefinitions.find(candidate => candidate.object_id === child.userData.objectId);
          child.visible = child === body || !other || child.position.distanceTo(body.position) > radius + getDisplayRadiusUnits(other);
        });
        if (firstNavigation) {
          startFocus(bodyFocusPose(body.position, radius, camera.position.clone().sub(controls.target), camera.fov, camera.aspect));
          setFocusMessage(`${result.name} | selected and focused`);
        }
      }
      if (firstNavigation) trackedBodyRef.current = { id, position: body.position.clone() };
    } else return;
    handledFocusRef.current = sequence;
  }, [focusRequest, renderDefinitions, moonFeatures, showMoonSurfaceTexture, showMoonLabels]);

  const handleResetView = () => {
    onResetNavigation();
    clearInspection();
    const camera = cameraRef.current;
    const controls = controlsRef.current;
    if (!camera || !controls) {
      return;
    }

    camera.position.set(0, CAMERA_START_DISTANCE, 0.001);
    camera.up.set(0, 0, 1);
    controls.target.set(0, 0, 0);
    controls.update();
  };

  const handleFocusSelected = () => {
    const camera = cameraRef.current;
    const controls = controlsRef.current;
    const selectedBody = sceneBodies.find(({ object }) => object.object_id === selectedObjectId);
    if (!camera || !controls || !selectedBody) {
      return;
    }

    const target = selectedBody.position.clone();
    const viewDirection = camera.position.clone().sub(controls.target);
    if (viewDirection.lengthSq() < 0.01) {
      viewDirection.set(0, 1, 0.001);
    }

    const displayRadius = getDisplayRadiusUnits(selectedBody.object);
    const focusDistance = Math.max(displayRadius * 2.2, selectedBody.object.object_type === "star" ? 14 : 0.08);
    controls.target.copy(target);
    camera.position.copy(target.clone().add(viewDirection.normalize().multiplyScalar(focusDistance)));
    controls.update();
  };

  return (
    <div className="viewer-shell">
      <div className="viewer-overlay">
        <div>
          <p className="viewer-kicker">{t("3D Viewer")}</p>
          <strong>{t(inspectionMode ? "Earth satellite inspection" : "True-distance positions; exaggerated body sizes")}</strong>
          <p role="status" className="focus-status" dir="ltr">{translateMessage(focusMessage, undefined, {isolateParameters:true})}</p>
          <p hidden={inspectionMode}>
            {t("Lines are provider-sampled orbital trajectories, not circular animations. Three.js remaps scientific ecliptic X/Y/Z into renderer X/Z/Y only after state validation.")}</p>
          {inspectionMode && <p>{t("Earth and satellite distances: 1 scene unit = 1,000 km. Snapshot inspection; independent of the Solar System clock.")}</p>}
        </div>
        <div className="viewer-actions">
          <button type="button" className="viewer-button" onClick={handleFocusSelected} disabled={!selectedObjectId}>
            {t("Focus selected")}</button>
          <button type="button" className="viewer-button secondary" onClick={handleResetView}>
            {t("Reset view")}</button>
        </div>
      </div>
      <div ref={hostRef} className="viewer-host" />
    </div>
  );
}

function createGenericBodyMesh(object: CelestialObject, radiusUnits: number): THREE.Group {
  const group = new THREE.Group();
  group.userData.objectId = object.object_id;
  const geometry = new THREE.SphereGeometry(radiusUnits, 28, 28);
  const material = new THREE.MeshStandardMaterial({
    color: object.display_color_hex,
    emissive: object.display_color_hex,
    emissiveIntensity: object.object_type === "star" ? 1.45 : 0.12,
    metalness: 0.05,
    roughness: object.object_type === "star" ? 0.2 : 0.82,
  });

  const mesh = new THREE.Mesh(geometry, material);
  mesh.userData.objectId = object.object_id;
  group.add(mesh);

  if (object.object_type === "star") {
    const glowGeometry = new THREE.SphereGeometry(radiusUnits * 1.3, 24, 24);
    const glowMaterial = new THREE.MeshBasicMaterial({
      color: object.display_color_hex,
      transparent: true,
      opacity: 0.18,
    });
    const glowMesh = new THREE.Mesh(glowGeometry, glowMaterial);
    glowMesh.userData.objectId = object.object_id;
    mesh.add(glowMesh);
  }

  return group;
}

function buildSceneBodies(objects: CelestialObject[]): SceneBody[] {
  return [...objects]
    .sort((left, right) => left.sort_order - right.sort_order)
    .map((object) => ({
      object,
      position: toThreeVector(objectDisplayPositionKm(object)).divideScalar(TRUE_DISTANCE_KM_PER_UNIT),
    }));
}

function getDisplayRadiusUnits(object: CelestialObject): number {
  const radiusKm = object.radius_km ?? 1_000;
  const earthRadiusRatio = radiusKm / 6_371;
  const baseRadius = Math.max(0.2, 0.24 + Math.log10(Math.max(earthRadiusRatio, 0.05) + 1) * 0.82);

  if (object.object_type === "star") {
    return Math.max(1.8, baseRadius * 2.1);
  }

  if (object.slug === "moon") {
    return Math.max(0.24, baseRadius * 0.78);
  }

  return baseRadius;
}

function toThreeVector(value: Vector3Kilometers): THREE.Vector3 {
  return new THREE.Vector3(value.x_km, value.z_km, value.y_km);
}

function updateOrbitLineOrigins(
  group: THREE.Group | null,
  positionsByObjectId: ReadonlyMap<string, Vector3Kilometers>,
): void {
  if (!group) {
    return;
  }
  for (const child of group.children) {
    const originObjectId = child.userData.originObjectId;
    const originKm = typeof originObjectId === "string"
      ? positionsByObjectId.get(originObjectId)
      : { x_km: 0, y_km: 0, z_km: 0 };
    if (originKm) {
      child.visible = true;
      child.position.copy(toThreeVector(originKm).divideScalar(TRUE_DISTANCE_KM_PER_UNIT));
    } else {
      child.visible = false;
    }
  }
}

function clearGroup(group: THREE.Group): void {
  while (group.children.length > 0) {
    const child = group.children[0];
    group.remove(child);
    disposeObjectTree(child);
  }
}

function disposeObjectTree(object: THREE.Object3D): void {
  object.children.slice().forEach((child) => disposeObjectTree(child));

  const geometry = (object as THREE.Mesh).geometry;
  if (geometry) {
    geometry.dispose();
  }

  const material = (object as THREE.Mesh).material;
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

function findObjectId(object: THREE.Object3D | null): string | null {
  let current: THREE.Object3D | null = object;
  while (current) {
    if (typeof current.userData.objectId === "string") {
      return current.userData.objectId;
    }
    current = current.parent;
  }
  return null;
}
