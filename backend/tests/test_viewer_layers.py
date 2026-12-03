from __future__ import annotations

import unittest
from pathlib import Path

from app.viewer import VIEWER_HTML


class ViewerLayerMarkupTests(unittest.TestCase):
    def test_compact_view_keeps_map_first_and_watches_layout_and_density(self) -> None:
        self.assertIn('grid-template-areas: "map" "controls" "selection"', VIEWER_HTML)
        self.assertLess(VIEWER_HTML.index('<main id="viewerMap"'), VIEWER_HTML.index('<aside id="viewerControls"'))
        self.assertIn('data-viewer-section="viewerMap"', VIEWER_HTML)
        self.assertIn('resizeViewportPan(camera, canvasViewport, nextViewport)', VIEWER_HTML)
        self.assertIn('new ResizeObserver(scheduleResize)', VIEWER_HTML)
        self.assertIn('watchDisplayDensity()', VIEWER_HTML)

    def test_local_launcher_cannot_inherit_public_preview_mode(self) -> None:
        launcher = (Path(__file__).resolve().parents[1] / "run-backend.bat").read_text()
        self.assertIn('set "SSV_PUBLIC_MODE=0"', launcher)
        self.assertIn('--host 127.0.0.1', launcher)
        self.assertIn('set "SSV_LOCAL_PORT=8000"', launcher)
        self.assertIn('if not "%~1"=="" set "SSV_LOCAL_PORT=%~1"', launcher)

    def test_satellite_controls_explain_public_restriction_and_loading(self) -> None:
        self.assertIn('id="satelliteModeNotice"', VIEWER_HTML)
        self.assertIn('aria-describedby="satelliteModeNotice satelliteLayerStatus"', VIEWER_HTML)
        self.assertIn('document.getElementById("satelliteModeNotice").hidden = false', VIEWER_HTML)
        self.assertIn('Satellite overlay disabled in public-preview mode.', VIEWER_HTML)
        self.assertIn('id="satelliteLayerStatus"', VIEWER_HTML)
        self.assertIn('uiText(status, "Loading satellites...")', VIEWER_HTML)
        self.assertIn('Satellite service unavailable; body and lunar search still work.', VIEWER_HTML)

    def test_light_year_shell_layer_replaces_au_shell_layer(self) -> None:
        self.assertIn('id="showLightYearShells"', VIEWER_HTML)
        self.assertIn('ctx.strokeText("1.0 ly"', VIEWER_HTML)
        self.assertIn('const intervalLy =', VIEWER_HTML)
        self.assertNotIn('id="showAuShellGrid"', VIEWER_HTML)

    def test_satellite_flag_toggle_and_owner_details_are_present(self) -> None:
        self.assertIn('id="showSatelliteFlags"', VIEWER_HTML)
        self.assertIn('satellite.owner_flag_emoji', VIEWER_HTML)
        self.assertIn('Nationality / owner', VIEWER_HTML)
        self.assertIn('CelesTrak SATCAT OWNER field', VIEWER_HTML)


    def test_selected_object_orbit_is_unrestricted_and_has_no_angle_sliders(self) -> None:
        self.assertNotIn('id="pitch"', VIEWER_HTML)
        self.assertNotIn('id="yaw"', VIEWER_HTML)
        self.assertNotIn('id="roll"', VIEWER_HTML)
        self.assertIn(
            "camera.pitch = normalizeSignedDegrees(drag.cameraPitch - dy * rotationScale)",
            VIEWER_HTML,
        )
        self.assertNotIn("clamp(drag.cameraPitch", VIEWER_HTML)
        self.assertIn("worldForSatellite(satelliteById(selectedId))", VIEWER_HTML)
    def test_simulation_clock_controls_and_fallback_disclosure_are_present(self) -> None:
        self.assertIn('id="simulationTime"', VIEWER_HTML)
        self.assertIn('id="toggleSimulation"', VIEWER_HTML)
        self.assertIn('id="returnToNow"', VIEWER_HTML)
        self.assertIn('id="simulationRate"', VIEWER_HTML)
        self.assertIn('id="simulationDateTime"', VIEWER_HTML)
        self.assertIn('from "/assets/js/simulation-clock.mjs"', VIEWER_HTML)
        self.assertIn('"/api/simulation/state?at_utc="', VIEWER_HTML)
        self.assertIn('"parent-relative-snapshot"', VIEWER_HTML)
        self.assertIn("retained the last successful state or cached snapshots", VIEWER_HTML)

    def test_active_ephemeris_provider_badge_is_visible_and_data_driven(self) -> None:
        self.assertIn('id="ephemerisProviderBadge"', VIEWER_HTML)
        self.assertIn("Loading ephemeris provider...", VIEWER_HTML)
        self.assertIn("payload.objects[0]?.data_quality?.label", VIEWER_HTML)
        self.assertIn("payload.provider_id", VIEWER_HTML)
        self.assertIn("payload.julian_date_tdb", VIEWER_HTML)
        self.assertIn("payload.fallback_reason", VIEWER_HTML)
        self.assertIn("Computational timescale", VIEWER_HTML)
        self.assertIn("Ephemeris target", VIEWER_HTML)

    def test_orbit_trails_follow_clock_provider_and_parent_origins(self) -> None:
        self.assertIn('id="orbitTrailStatus"', VIEWER_HTML)
        self.assertIn('const MAJOR_TRAJECTORY_IDS =', VIEWER_HTML)
        self.assertIn('const SUPPLEMENTAL_TRAJECTORY_IDS =', VIEWER_HTML)
        self.assertIn('"/api/orbits?objects=" + MAJOR_TRAJECTORY_IDS', VIEWER_HTML)
        self.assertIn('"&at_utc=" + encodeURIComponent(requestedAtUtc)', VIEWER_HTML)
        self.assertIn("trail.origin_object_id", VIEWER_HTML)
        self.assertIn("rebuildOrbitTrailGeometryCache()", VIEWER_HTML)
        self.assertIn("void loadOrbitTrails();", VIEWER_HTML)
        self.assertIn("major-body trajectories", VIEWER_HTML)
        self.assertIn("supplemental Horizons", VIEWER_HTML)
    def test_universal_search_covers_bodies_satellites_and_official_lunar_features(self) -> None:
        self.assertIn('role="combobox"', VIEWER_HTML)
        self.assertIn('id="universalSearchResults"', VIEWER_HTML)
        self.assertIn('from "/assets/js/universal-search.mjs"', VIEWER_HTML)
        self.assertIn('from "/assets/js/lunar-navigation.mjs"', VIEWER_HTML)
        self.assertIn("prepareMoonSearchRecords", VIEWER_HTML)
        self.assertIn("navigateToObjectFromSearch", VIEWER_HTML)
        self.assertIn("navigateToMoonFeature", VIEWER_HTML)
        self.assertIn("drawSelectedMoonFeature", VIEWER_HTML)
        self.assertIn("USGS/IAU Gazetteer of Planetary Nomenclature", VIEWER_HTML)

    def test_interaction_performance_caches_are_present(self) -> None:
        self.assertIn('from "/assets/js/viewport-paths.mjs"', VIEWER_HTML)
        self.assertIn('strokeDashedPolylineInViewport(ctx, points.map(world => projectWorld(world, projection))', VIEWER_HTML)
        self.assertIn("cameraRotationCache", VIEWER_HTML)
        self.assertIn("prepareMoonGpuTexture", VIEWER_HTML)
        self.assertIn('id="moonLayer"', VIEWER_HTML)
        self.assertIn('moonLayerCanvas.getContext("webgl"', VIEWER_HTML)
        self.assertIn("gl.enable(gl.SCISSOR_TEST)", VIEWER_HTML)
        self.assertIn("moonWebGlRenderer?.clear()", VIEWER_HTML)
        self.assertIn('id="sceneLayer"', VIEWER_HTML)
        self.assertNotIn("const resolutionScale = isInteracting ? 0.5 : 1", VIEWER_HTML)
        self.assertIn("const width = Math.max(1, Math.round(canvas.clientWidth))", VIEWER_HTML)
        self.assertIn('point.object.object_id !== "moon"', VIEWER_HTML)
        self.assertIn("const textLabelLimit = isInteracting ? Math.min(maxLabels, 48) : maxLabels", VIEWER_HTML)
        self.assertIn("gl.drawElements(gl.TRIANGLES", VIEWER_HTML)
        self.assertIn("gl.LINEAR_MIPMAP_LINEAR", VIEWER_HTML)
        self.assertIn("gl.generateMipmap(gl.TEXTURE_2D)", VIEWER_HTML)
        self.assertIn("releaseMoonGpuStagingMemory", VIEWER_HTML)
        self.assertNotIn('globalCompositeOperation = "destination-out"', VIEWER_HTML)
        self.assertIn("moonLabelLayoutCache", VIEWER_HTML)
        self.assertIn("satelliteTrackWorldCache", VIEWER_HTML)
        self.assertIn('drag?.mode !== "rotate" ? 3 : 1', VIEWER_HTML)
        self.assertEqual(VIEWER_HTML.count("const sampleStep = trajectorySampleStep()"), 2)
        self.assertNotIn("const sampleStep = isInteracting ? 3 : 1", VIEWER_HTML)
        self.assertIn("satelliteLayerMayBeVisible", VIEWER_HTML)
        self.assertIn('const lunarInspectionMode = selectedId === "moon" && camera.zoom >= 2000', VIEWER_HTML)


if __name__ == "__main__":
    unittest.main()
