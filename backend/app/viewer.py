from __future__ import annotations

VIEWER_HTML = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title data-i18n="">Sol System Viewer</title>
  <link rel="stylesheet" href="/assets/js/saved-places.css">
  <style>
    :root {
      color-scheme: dark;
      font-family: "Times New Roman", Times, serif;
      background: #000;
      color: #edf3ff;
      --panel: rgba(10, 13, 20, 0.94);
      --line: rgba(201, 215, 255, 0.18);
      --muted: #aab6cf;
      --accent: #d8b96e;
      --warning: #f0b36c;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      height: 100vh;
      height: 100dvh;
      min-height: 100vh;
      min-height: 100dvh;
      background: #000;
      overflow: hidden;
    }
    .app {
      display: grid;
      grid-template-columns: 360px minmax(0, 1fr) 390px;
      grid-template-areas: "controls map selection";
      height: 100vh;
      height: 100dvh;
      min-height: 0;
    }
    #viewerControls { grid-area: controls; }
    #viewerSelection { grid-area: selection; }
    .viewer-navigation { display: none; }
    aside {
      height: 100%;
      min-width: 0;
      min-height: 0;
      border-right: 1px solid var(--line);
      background: var(--panel);
      padding: 18px;
      overflow-x: hidden;
      overflow-y: auto;
      overscroll-behavior: contain;
      scrollbar-gutter: stable;
    }
    .details {
      border-right: 0;
      border-left: 1px solid var(--line);
    }
    h1, h2, h3, p { margin-top: 0; }
    h1 { font-size: 2rem; line-height: 1; margin-bottom: 8px; }
    h2 { font-size: 1.15rem; margin: 16px 0 10px; }
    p { color: var(--muted); }
    .badge {
      display: inline-flex;
      border: 1px solid rgba(216, 185, 110, 0.4);
      background: rgba(216, 185, 110, 0.12);
      color: #f4dfad;
      border-radius: 999px;
      padding: 5px 9px;
      font-size: 0.82rem;
      margin-bottom: 14px;
    }
    .toolbar {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 14px 0 18px;
    }
    button, input[type="search"], input[type="datetime-local"], select {
      font: inherit;
      color: inherit;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.04);
      border-radius: 7px;
      padding: 8px 10px;
    }
    button { cursor: pointer; }
    button:hover { border-color: rgba(216,185,110,0.42); }
    button:disabled { cursor: wait; opacity: 0.55; }
    input[type="search"] {
      width: 100%;
      margin: 0;
    }
    .universal-search {
      position: relative;
      margin-bottom: 10px;
    }
    .search-results {
      position: absolute;
      z-index: 20;
      top: calc(100% + 6px);
      left: 0;
      right: 0;
      display: grid;
      max-height: min(420px, 56vh);
      overflow-y: auto;
      padding: 6px;
      border: 1px solid rgba(216,185,110,0.38);
      border-radius: 9px;
      background: rgba(5, 7, 12, 0.98);
      box-shadow: 0 18px 42px rgba(0,0,0,0.72);
    }
    .search-results[hidden] { display: none; }
    #satelliteModeNotice[hidden], #satelliteLayerStatus[hidden] { display: none; }
    .search-result {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      gap: 4px 10px;
      width: 100%;
      border-color: transparent;
      text-align: left;
    }
    .search-result:hover,
    .search-result.active {
      border-color: rgba(216,185,110,0.5);
      background: rgba(216,185,110,0.13);
    }
    .search-result-name {
      min-width: 0;
      overflow-wrap: anywhere;
      font-weight: 700;
    }
    .search-result-kind {
      color: #f4dfad;
      font-size: 0.76rem;
      letter-spacing: 0.06em;
      text-transform: uppercase;
    }
    .search-result-meta {
      grid-column: 1 / -1;
      color: var(--muted);
      font-size: 0.8rem;
      line-height: 1.25;
    }
    .search-message {
      padding: 9px;
      color: var(--muted);
      font-size: 0.84rem;
      line-height: 1.35;
    }
    .search-help {
      display: block;
      margin: 6px 0 0;
      color: var(--muted);
      font-size: 0.8rem;
      line-height: 1.3;
    }
    .status-panel, .simulation-controls, .layer-controls, .transit-controls {
      display: grid;
      gap: 10px;
      margin: 0 0 18px;
      padding: 12px;
      border: 1px solid var(--line);
      border-radius: 7px;
      background: rgba(255,255,255,0.035);
    }

    .simulation-time {
      color: #f6d78f;
      font-size: 1.04rem;
      font-variant-numeric: tabular-nums;
      overflow-wrap: anywhere;
    }
    .simulation-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    .simulation-grid {
      display: grid;
      grid-template-columns: 92px minmax(0, 1fr);
      gap: 10px;
      align-items: center;
      color: var(--muted);
      font-size: 0.9rem;
    }
    .simulation-grid select,
    .simulation-grid input { width: 100%; }
    .simulation-warning {
      color: var(--warning);
      line-height: 1.35;
    }
    .transit-row {
      display: grid;
      grid-template-columns: 92px minmax(0, 1fr);
      gap: 10px;
      align-items: center;
      color: var(--muted);
      font-size: 0.9rem;
    }
    .transit-row select,
    .transit-row input { width: 100%; }
    .transit-result {
      color: #d7e8ff;
      line-height: 1.35;
    }
    input[type="range"] { width: 100%; }
    .checkbox-row {
      display: flex;
      gap: 8px;
      align-items: flex-start;
      color: var(--muted);
    }
    .satellite-legend {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 6px 10px;
      padding-top: 4px;
      border-top: 1px solid var(--line);
      color: var(--muted);
      font-size: 0.8rem;
    }
    .legend-item {
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .legend-swatch {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: var(--legend-color);
      box-shadow: 0 0 7px color-mix(in srgb, var(--legend-color) 70%, transparent);
      flex: 0 0 auto;
    }
    .legend-note {
      grid-column: 1 / -1;
      line-height: 1.3;
    }
    .details a { color: #a9c9f5; }
    .object-list {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .object-folder {
      display: grid;
      gap: 7px;
      padding: 9px;
      border: 1px solid rgba(201, 215, 255, 0.12);
      border-radius: 8px;
      background: rgba(255,255,255,0.025);
    }
    .object-folder-title {
      color: #f4dfad;
      font-size: 0.78rem;
      letter-spacing: 0.09em;
      text-transform: uppercase;
    }
    .object-system-root,
    .object-system-node {
      display: grid;
      gap: 8px;
      border: 1px solid rgba(201, 215, 255, 0.14);
      border-radius: 9px;
      padding: 8px;
      background: rgba(255,255,255,0.018);
    }
    .object-system-root > summary,
    .object-system-node > summary {
      cursor: pointer;
      color: #f4dfad;
      font-size: 0.82rem;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      user-select: none;
    }
    .object-system-node {
      margin-left: 10px;
    }
    .object-row {
      display: grid;
      grid-template-columns: 12px 1fr auto;
      gap: 10px;
      align-items: center;
      width: 100%;
      text-align: left;
    }
    .object-row.selected {
      border-color: rgba(216,185,110,0.55);
      background: rgba(216,185,110,0.12);
    }
    .object-row.drag-over {
      border-color: rgba(98,242,255,0.72);
      background: rgba(98,242,255,0.12);
    }
    .sort-row {
      display: grid;
      grid-template-columns: 72px 1fr;
      gap: 10px;
      align-items: center;
      color: var(--muted);
      margin: 0 0 10px;
    }
    .sort-row select { width: 100%; }
    .object-main { min-width: 0; }
    .focus-button {
      padding: 5px 8px;
      font-size: 0.82rem;
      color: #f4dfad;
    }
    .swatch {
      width: 12px;
      height: 12px;
      border-radius: 999px;
    }
    .provider-badge {
      display: inline-flex;
      width: fit-content;
      margin-top: 8px;
      padding: 4px 8px;
      border: 1px solid #8f7440;
      border-radius: 999px;
      color: #f4dfad;
      background: #171208;
      font-size: 0.78rem;
      letter-spacing: 0.03em;
    }
    .object-id, .mini-line {
      display: block;
      color: var(--muted);
      font-size: 0.86rem;
    }
    main {
      grid-area: map;
      position: relative;
      min-width: 0;
      min-height: 0;
      height: 100%;
      background: #000;
      overflow: hidden;
    }
    .scene-canvas {
      position: absolute;
      inset: 0;
      display: block;
      width: 100%;
      height: 100%;
      touch-action: none;
    }
    #sceneLayer {
      z-index: 0;
      pointer-events: none;
    }
    #moonLayer {
      z-index: 1;
      pointer-events: none;
    }
    #map {
      z-index: 2;
      cursor: grab;
    }
    #map.panning { cursor: grabbing; }
    #map.rotating { cursor: all-scroll; }
    .map-label {
      position: absolute;
      z-index: 3;
      left: 18px;
      bottom: 18px;
      color: var(--muted);
      background: rgba(0,0,0,0.60);
      border: 1px solid var(--line);
      border-radius: 7px;
      padding: 8px 10px;
      max-width: min(680px, calc(100% - 36px));
      max-height: 35%;
      overflow-y: auto;
    }
    .scale-note {
      margin-top: 10px;
      padding: 10px;
      border: 1px solid var(--line);
      border-radius: 7px;
      background: rgba(255,255,255,0.035);
    }
    dl {
      margin: 0;
      display: grid;
      gap: 10px;
    }
    dt {
      color: var(--muted);
      font-size: 0.76rem;
      text-transform: uppercase;
      letter-spacing: 0.08em;
    }
    dd {
      margin: 3px 0 0;
      overflow-wrap: anywhere;
    }
    code { color: #d7e8ff; }
    .empty { color: var(--muted); }
    .warning { color: var(--warning); }
    .motion-details {
      margin-top: 18px;
      padding-top: 16px;
      border-top: 1px solid var(--line);
    }
    .motion-details h3 { margin-bottom: 8px; }
    .motion-note {
      color: var(--muted);
      font-size: 0.88rem;
      line-height: 1.4;
    }
    @media (max-width: 1100px) {
      body { height: auto; overflow: auto; }
      .viewer-navigation {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 6px;
        padding: 6px;
        position: sticky;
        top: 0;
        z-index: 30;
        background: #0a0d14;
        border-bottom: 1px solid var(--line);
      }
      .viewer-navigation button { min-width: 0; overflow-wrap: anywhere; }
      .app {
        grid-template-columns: minmax(0, 1fr);
        grid-template-areas: "map" "controls" "selection";
        height: auto;
      }
      aside, .details {
        height: auto;
        max-height: 75vh;
        max-height: 75dvh;
        border: 0;
        border-bottom: 1px solid var(--line);
      }
      main { height: 68vh; height: 68dvh; min-height: 220px; }
      main, aside { scroll-margin-top: 64px; }
    }
  </style>
  <link rel="stylesheet" href="/assets/js/i18n.css">
</head>
<body>
  <nav class="viewer-navigation" aria-label="Sol System Viewer" data-i18n-attrs="aria-label">
    <button type="button" data-viewer-section="viewerMap" data-i18n="">Map</button>
    <button type="button" data-viewer-section="viewerControls" data-i18n="">Controls</button>
    <button type="button" data-viewer-section="viewerSelection" data-i18n="">Selection</button>
  </nav>
  <div class="app">
    <main id="viewerMap" tabindex="-1">
      <canvas id="sceneLayer" class="scene-canvas" aria-hidden="true"></canvas>
      <canvas id="moonLayer" class="scene-canvas" aria-hidden="true"></canvas>
      <canvas id="map" class="scene-canvas" aria-label="True-distance heliocentric map"></canvas>
      <div class="map-label" data-i18n="">Projection: heliocentric ecliptic J2000 x/y/z. Only states returned by the active clock provider are recalculated at the displayed UTC. Cached bodies retain their source epochs; parent-relative marker motion is a display approximation. Distances are proportional; body markers are enlarged.</div>
    </main>
    <aside id="viewerControls" tabindex="-1">
      <h1 data-i18n="">Sol System Viewer</h1>
      <span class="badge" data-i18n="">Backend scientific prototype</span>
      <section id="pilotHelp" aria-label="Getting started and sharing" data-i18n-attrs="aria-label"></section>
      <p data-i18n="">True-distance heliocentric view. Left-drag pans. Right-click drag orbits a full 360 degrees around the selected object without centering it: horizontal yaw, unrestricted vertical pitch, Shift + horizontal roll. Wheel zooms deeply at the cursor. Space selects the Sun without recentering. With the Moon selected, arrow keys traverse its surface view.</p>
      <div class="toolbar" role="group" aria-label="Camera controls" data-i18n-attrs="aria-label">
        <button id="manualSync" type="button" data-i18n="">Manual sync</button>
        <button id="zoomSelected" type="button" data-i18n="">Zoom selected</button>
        <button id="resetCamera" type="button" data-i18n="">Reset camera</button>
        <button id="openSavedPlaces" type="button" data-i18n="">Pins &amp; bookmarks</button>
      </div>
      <section class="status-panel" aria-label="Sync status" data-i18n-attrs="aria-label">
        <strong data-i18n="">Sync status</strong>
        <span id="syncStatus" class="mini-line" data-i18n="">Loading status...</span>
        <span id="catalogCoverage" class="mini-line" data-i18n="">Artificial-object coverage not yet checked.</span>
      </section>
      <section class="simulation-controls" aria-label="Simulation time controls" data-i18n-attrs="aria-label">
        <strong data-i18n="">Simulation time (UTC)</strong>
        <time id="simulationTime" class="simulation-time" datetime="" data-i18n="">Initializing clock...</time>
        <div class="simulation-actions">
          <button id="toggleSimulation" type="button" data-i18n="">Pause</button>
          <button id="returnToNow" type="button" data-i18n="">Return to now</button>
        </div>
        <label class="simulation-grid" for="simulationRate"><span data-i18n="">Rate</span>
          <select id="simulationRate">
            <option value="1" data-i18n="">1x real time</option>
            <option value="60" data-i18n="">60x (1 min/s)</option>
            <option value="3600" data-i18n="">3,600x (1 hr/s)</option>
            <option value="86400" data-i18n="">86,400x (1 day/s)</option>
          </select>
        </label>
        <label class="simulation-grid" for="simulationDateTime"><span data-i18n="">Set UTC</span>
          <input id="simulationDateTime" type="datetime-local" min="1800-01-01T00:00:00" max="2050-12-31T23:59:59" step="1">
        </label>
        <button id="setSimulationTime" type="button" data-i18n="">Apply UTC time</button>
        <span id="simulationStatus" class="mini-line" data-i18n="">Loading time-aware planetary state...</span>
        <span id="ephemerisProviderBadge" class="provider-badge" data-i18n="">Loading ephemeris provider...</span>
        <span id="orbitTrailStatus" class="mini-line" data-i18n="">Loading clock-consistent trajectories...</span>
        <span class="mini-line" data-i18n="">NASA/JPL's approximate model is the default (1800-2050). DE440s requires explicit development opt-in; its presence alone does not activate it. The badge identifies the model actually used.</span>
      </section>
      <section class="transit-controls" aria-label="Transit estimator" data-i18n-attrs="aria-label">
        <strong data-i18n="">Turn-and-burn transit estimate</strong>
        <label class="transit-row" for="transitOrigin"><span data-i18n="">Origin</span><select id="transitOrigin"></select></label>
        <label class="transit-row" for="transitDestination"><span data-i18n="">Destination</span><select id="transitDestination"></select></label>
        <label class="transit-row" for="transitSpeed"><span data-i18n="">Speed (km/s)</span><input id="transitSpeed" type="number" min="0.001" step="0.1" value="30"></label>
        <span class="mini-line" data-i18n="">Speed is peak km/s at the midpoint. The estimate assumes constant acceleration for the first half, then a midpoint flip and equal braking to arrive at rest.</span>
        <div id="transitResult" class="transit-result mini-line" data-i18n="">Load objects to estimate transit time.</div>
      </section>

      <section class="layer-controls" aria-label="Layer controls" data-i18n-attrs="aria-label">
        <label class="checkbox-row"><input id="showLightYearGrid" type="checkbox" checked> <span data-i18n="">Show the 3D interstellar reference lattice. Each grid interval is exactly 1 light-year.</span></label>
        <label class="checkbox-row"><input id="showLightYearShells" type="checkbox" checked> <span data-i18n="">Show Sun-centered wireframe distance shells every 0.1 light-year, refining to 0.01 light-year at deep zoom. The 1.0 light-year shell is emphasized.</span></label>
        <label class="checkbox-row"><input id="showVelocityArrows" type="checkbox" checked> <span data-i18n="">Show projected velocity arrows. Click an arrow for motion data at the state-vector epoch.</span></label>
        <label class="checkbox-row"><input id="showNorthMarkers" type="checkbox" checked> <span data-i18n="">Show the Moon reference north marker for ecliptic +Z; this is not a physical spin-pole solution.</span></label>
        <label class="checkbox-row"><input id="showMoonTexture" type="checkbox" checked> <span data-i18n="">GPU-rendered Moon surface from the NASA SVS runtime asset when available, with a safe CPU fallback. Deep zoom enabled for surface inspection.</span></label>
        <label class="checkbox-row"><input id="showMoonLabels" type="checkbox" checked> <span data-i18n="">Official Moon labels from the USGS/IAU Gazetteer, filtered by zoom.</span></label>
        <label class="checkbox-row"><input id="showAsteroidBelt" type="checkbox" checked> <span data-i18n="">Show derived main asteroid belt guide between Mars and Jupiter. This is a visual region layer, not individual asteroid ephemerides.</span></label>
        <label class="checkbox-row"><input id="showSatellites" type="checkbox" aria-describedby="satelliteModeNotice satelliteLayerStatus"> <span data-i18n="">Show a balanced CelesTrak satellite sample: stations, visual, weather, GPS, GEO, and science. Lower precision: Earth-centered TEME TLE/SGP4 overlay.</span></label>
        <p id="satelliteModeNotice" class="mini-line" hidden>
          <span data-i18n="">Satellite overlay disabled in public-preview mode. Inspect cached satellites in the public catalog instead.</span>
          <a href="/catalog" data-i18n="">Public artificial-object catalog</a>
        </p>
        <p id="satelliteLayerStatus" class="mini-line" role="status" hidden></p>
        <label class="checkbox-row"><input id="showSatelliteFlags" type="checkbox" checked> <span data-i18n="">Show each available SATCAT owner-country emoji flag one space after the satellite name. Joint programs can show more than one flag; organizations and historical regions are not assigned a false nationality.</span></label>
        <label class="checkbox-row"><input id="showSatelliteTracks" type="checkbox" checked> <span data-i18n="">Show satellite orbit tracks: sampled SGP4 trajectories for roughly one orbital period.</span></label>
        <div class="satellite-legend" aria-label="Artificial satellite color legend" data-i18n-attrs="aria-label">
          <span class="legend-item"><i class="legend-swatch" style="--legend-color:#62f2ff"></i>Stations</span>
          <span class="legend-item"><i class="legend-swatch" style="--legend-color:#f4d77a"></i>Visual</span>
          <span class="legend-item"><i class="legend-swatch" style="--legend-color:#75b8ff"></i>Weather</span>
          <span class="legend-item"><i class="legend-swatch" style="--legend-color:#7ee2a8"></i>GPS operations</span>
          <span class="legend-item"><i class="legend-swatch" style="--legend-color:#ff9fc9"></i>Geosynchronous</span>
          <span class="legend-item"><i class="legend-swatch" style="--legend-color:#c8b3ff"></i>Science</span>
          <span class="legend-note" data-i18n="">Marker and orbit-track colors identify CelesTrak source groups only. They do not encode ownership, health, precision, or composition.</span>
        </div>
      </section>
      <p class="scale-note" data-i18n="">Only true distance remains. Body dots and labels are enlarged for inspection, but positions remain proportional in kilometers.</p>
      <h2 data-i18n="">Find and navigate</h2>
      <div id="universalSearch" class="universal-search">
        <input id="objectSearch" type="search" placeholder="Earth, Mare Tranquillitatis, ISS..." autocomplete="off" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="universalSearchResults" data-i18n-attrs="placeholder">
        <div id="universalSearchResults" class="search-results" role="listbox" hidden></div>
        <span id="universalSearchStatus" class="search-help" data-i18n="">Search catalog bodies and official USGS/IAU lunar features. Artificial satellites join after their catalog loads.</span>
      </div>
      <section id="savedPlaces" aria-label="Private pins and bookmarks" data-i18n-attrs="aria-label"></section>
      <h2 data-i18n="">Objects</h2>
      <p><a href="/catalog" target="_blank" rel="noopener" data-i18n="">Explore the full public artificial-object catalog</a><br>
      <span class="mini-line" data-i18n="">Search spacecraft, rocket bodies, debris and unavailable public records. Opens a separate Earth-centered inspection view.</span></p>
      <label class="sort-row" for="objectSortMode"><span data-i18n="">Sort</span><select id="objectSortMode"><option value="default" data-i18n="">Default order</option><option value="alpha" data-i18n="">Alphabetized</option><option value="custom" data-i18n="">Custom drag order</option></select></label>
      <div id="objectList" class="object-list"></div>
    </aside>

    <aside id="viewerSelection" class="details" tabindex="-1">
      <h2 data-i18n="">Selection</h2>
      <div id="details" class="empty" data-i18n="">Click a body or label on the map, or select an object ID.</div>
    </aside>
  </div>

  <script type="module">
import {uiText, installLanguages, onLanguageChange, bodyName, bodySearchNames, t} from "/assets/js/i18n.mjs";
import {uiDiagnostic, diagnosticHtml} from "/assets/js/diagnostics.mjs";

    import {configurePilot, recordEvent} from "/assets/js/pilot-client.mjs";
    import {describeBodyData, describeCatalogCoverage} from "/assets/js/data-status.mjs";
    import {strokeDashedPolylineInViewport} from "/assets/js/viewport-paths.mjs";
    import {resizeViewportPan, viewportBaseScale} from "/assets/js/viewer-viewport.mjs";
    import {createSavedPlaces} from "/assets/js/saved-places.mjs";
    import {lunarSurfaceNormal, pickLunarCoordinates} from "/assets/js/surface-coordinates.mjs";
    import {readShareLink, makeShareLink, gazetteerId} from "/assets/js/share-links.mjs";
    let pilot = {public_mode:true, usage_enabled:false};
    function satelliteOverlayAllowed() {
      return !pilot.public_mode || (pilot.desktop_mode && pilot.satellite_overlay_enabled);
    }
    let satelliteLoadInFlight = false;
    let satelliteTracksInFlight = false;
    import {
      SimulationClock,
      formatUtcDateTimeInput,
      parseUtcDateTimeInput,
    } from "/assets/js/simulation-clock.mjs";
    import {
      normalizeSearchText,
      searchCandidates,
    } from "/assets/js/universal-search.mjs";
    import {
      cameraAnglesForLunarNormal,
    } from "/assets/js/lunar-navigation.mjs";
    import {isFixedReference, placeReferenceObjects, referenceOffsetKm} from "/assets/js/reference-positions.mjs";

    installLanguages(document.querySelector("aside"));

    // IAU 2012 exact astronomical unit; one light-year is c times one Julian year (365.25 days).
    const AU_KM = 149597870.7;
    const LIGHT_YEAR_KM = 9460730472580.8;
    const LIGHT_YEAR_AU = LIGHT_YEAR_KM / AU_KM;
    const MAX_ZOOM = 2000000;
    const FOCUS_ZOOM = 4500;
    const SATELLITE_FOCUS_ZOOM = 250000;
    // SGP4 uses the WGS-72 Earth model; this is its equatorial radius.
    const WGS72_EARTH_RADIUS_KM = 6378.135;
    const VIEW_CENTER_WORLD = { x: 0, y: 0, z: 0 };
    const canvas = document.getElementById("map");
    const sceneLayerCanvas = document.getElementById("sceneLayer");
    const sceneContext = sceneLayerCanvas.getContext("2d");
    const annotationContext = canvas.getContext("2d");
    let ctx = sceneContext;
    const moonLayerCanvas = document.getElementById("moonLayer");
    const list = document.getElementById("objectList");
    const details = document.getElementById("details");
    const syncStatus = document.getElementById("syncStatus");
    const simulationTimeElement = document.getElementById("simulationTime");
    const simulationStatus = document.getElementById("simulationStatus");
    const ephemerisProviderBadge = document.getElementById("ephemerisProviderBadge");
    const orbitTrailStatus = document.getElementById("orbitTrailStatus");
    const toggleSimulationButton = document.getElementById("toggleSimulation");
    const returnToNowButton = document.getElementById("returnToNow");
    const simulationRateInput = document.getElementById("simulationRate");
    const simulationDateTimeInput = document.getElementById("simulationDateTime");
    const setSimulationTimeButton = document.getElementById("setSimulationTime");
    const resetCameraButton = document.getElementById("resetCamera");
    const zoomSelectedButton = document.getElementById("zoomSelected");
    const manualSyncButton = document.getElementById("manualSync");
    const universalSearchElement = document.getElementById("universalSearch");
    const objectSearchInput = document.getElementById("objectSearch");
    const universalSearchResults = document.getElementById("universalSearchResults");
    const universalSearchStatus = document.getElementById("universalSearchStatus");
    const objectSortModeInput = document.getElementById("objectSortMode");
    const transitOriginInput = document.getElementById("transitOrigin");
    const transitDestinationInput = document.getElementById("transitDestination");
    const transitSpeedInput = document.getElementById("transitSpeed");
    const transitResult = document.getElementById("transitResult");
    const showLightYearGridInput = document.getElementById("showLightYearGrid");
    const showLightYearShellsInput = document.getElementById("showLightYearShells");
    const showVelocityArrowsInput = document.getElementById("showVelocityArrows");
    const showNorthMarkersInput = document.getElementById("showNorthMarkers");
    const showMoonTextureInput = document.getElementById("showMoonTexture");
    const showMoonLabelsInput = document.getElementById("showMoonLabels");
    const showAsteroidBeltInput = document.getElementById("showAsteroidBelt");
    const showSatellitesInput = document.getElementById("showSatellites");
    const showSatelliteFlagsInput = document.getElementById("showSatelliteFlags");
    const showSatelliteTracksInput = document.getElementById("showSatelliteTracks");


    const MODEL_MINIMUM_TIME_MS = Date.parse("1800-01-01T00:00:00Z");
    const MODEL_MAXIMUM_TIME_MS = Date.parse("2050-12-31T23:59:59Z");
    const simulationClock = new SimulationClock({
      initialSimulationTimeMs: Date.now(),
      initialWallTimeMs: Date.now(),
      minimumTimeMs: MODEL_MINIMUM_TIME_MS,
      maximumTimeMs: MODEL_MAXIMUM_TIME_MS,
    });
    const MAJOR_TRAJECTORY_IDS = "mercury,venus,earth,moon,mars,jupiter,saturn,uranus,neptune";
    const SUPPLEMENTAL_TRAJECTORY_IDS = "ceres,pallas,juno,vesta,hygiea,psyche,lutetia,ida,mathilde,davida,interamnia,gaspra,itokawa,didymos,apophis,bennu,ryugu,eros,voyager_1,voyager_2,pioneer_10,pioneer_11,new_horizons";
    let simulationState = null;
    let simulationFetchInFlight = false;
    let simulationCalculationFailed = false;
    let lastSimulationFetchWallTimeMs = 0;
    let snapshotObjects = [];
    let snapshotObjectIndex = new Map();
    let objects = [];
    let objectIndex = new Map();
    let orbitTrails = [];
    let orbitTrailWorldCache = [];
    let orbitTrailRequestToken = 0;
    let asteroidBelt = null;
    let asteroidBeltWorldCache = [];
    let satellites = [];
    let satelliteIndex = new Map();
    let satelliteTracks = [];
    let satelliteWorldCache = [];
    let satelliteTrackWorldCache = [];
    let satelliteLayerRadiusAu = 0;
    let satelliteLabelWidthCache = new Map();
    let smallBodyMetadata = new Map();
    let plotted = [];
    let satellitePlotted = [];
    let selectedId = "earth";
    let motionDetailsId = null;
    let camera = { x: 0, y: 0, zoom: 1, pitch: 0, yaw: 0, roll: 0 };
    let cameraRotationCache = { key: "" };
    let drag = null;
    let isInteracting = false;
    let redrawFrame = null;
    let objectFilter = "";
    let showMoonTexture = true;
    let showMoonLabels = true;
    let showSatellites = false;
    let showSatelliteFlags = true;
    let showSatelliteTracks = true;
    let showAsteroidBelt = true;
    let showLightYearGrid = true;
    let showLightYearShells = true;
    let showVelocityArrows = true;
    let showNorthMarkers = true;
    let moonTextureReady = false;
    let moonTextureFailed = false;
    let moonTextureImage = new Image();
    const moonTextureCanvas = document.createElement("canvas");
    const moonTextureContext = moonTextureCanvas.getContext("2d", { willReadFrequently: true });
    const moonGpuTextureCanvas = document.createElement("canvas");
    const moonGpuTextureContext = moonGpuTextureCanvas.getContext("2d", { alpha: false });
    let moonTextureData = null;
    let moonTextureWidth = 0;
    let moonTextureHeight = 0;
    let moonSphereCache = { key: "", canvas: null };
    let moonWebGlRenderer = null;
    let canvasViewport = null;
    let canvasPixelRatio = null;
    let resizeFrame = null;
    let moonLabelRecords = [];
    let moonSearchRecords = [];
    let selectedMoonFeature = null;
    let savedPlaces = null;
    let workspaceRecords = [];
    let personalPinCache = [];
    let plottedPersonalPins = [];
    let selectedSurfacePin = null;
    let moonLabelsLoading = true;
    let moonLabelsFailed = false;
    let universalSearchCandidates = [];
    let visibleSearchResults = [];
    let activeSearchResultIndex = -1;
    let satelliteSearchAttempted = false;
    let satelliteSearchLoading = false;
    let moonLabelLayoutCache = { key: "", candidates: [], maxLabels: 0 };
    const SORT_MODE_KEY = "solSystemViewer.objectSortMode";
    const CUSTOM_ORDER_KEY = "solSystemViewer.customObjectOrder";
    let sortMode = localStorage.getItem(SORT_MODE_KEY) || "default";
    let customOrder = loadCustomOrder();
    const OBJECT_FOLDER_ORDER = [
      "Solar primary",
      "Mercury system",
      "Venus system",
      "Earth system",
      "Mars system",
      "Jupiter system",
      "Saturn system",
      "Uranus system",
      "Neptune system",
      "Outbound spacecraft",
      "Asteroids and dwarf planets",
      "Other objects",
      "System reference",
      "Alpha Centauri AB system",
      "Proxima Centauri system",
    ];
    const OBJECT_FOLDER_BY_ID = new Map(Object.entries({
      sun: "Solar primary",
      mercury: "Mercury system",
      venus: "Venus system",
      earth: "Earth system",
      moon: "Earth system",
      mars: "Mars system",
      phobos: "Mars system",
      deimos: "Mars system",
      jupiter: "Jupiter system",
      io: "Jupiter system",
      europa: "Jupiter system",
      ganymede: "Jupiter system",
      callisto: "Jupiter system",
      saturn: "Saturn system",
      mimas: "Saturn system",
      enceladus: "Saturn system",
      tethys: "Saturn system",
      dione: "Saturn system",
      rhea: "Saturn system",
      titan: "Saturn system",
      hyperion: "Saturn system",
      iapetus: "Saturn system",
      uranus: "Uranus system",
      ariel: "Uranus system",
      umbriel: "Uranus system",
      titania: "Uranus system",
      oberon: "Uranus system",
      miranda: "Uranus system",
      neptune: "Neptune system",
      triton: "Neptune system",
      nereid: "Neptune system",
      voyager_1: "Outbound spacecraft",
      voyager_2: "Outbound spacecraft",
      pioneer_10: "Outbound spacecraft",
      pioneer_11: "Outbound spacecraft",
      new_horizons: "Outbound spacecraft",
      alpha_centauri_system: "System reference",
      alpha_centauri_a: "Alpha Centauri AB system",
      alpha_centauri_b: "Alpha Centauri AB system",
      proxima_centauri: "Proxima Centauri system",
      proxima_centauri_b: "Proxima Centauri system",
      proxima_centauri_d: "Proxima Centauri system",
    }));
    const DISTANT_STELLAR_SYSTEM_IDS = new Set([
      "alpha_centauri_system",
      "alpha_centauri_a",
      "alpha_centauri_b",
      "proxima_centauri",
      "proxima_centauri_b",
      "proxima_centauri_d",
    ]);
    const OUTBOUND_SPACECRAFT_IDS = new Set([
      "voyager_1",
      "voyager_2",
      "pioneer_10",
      "pioneer_11",
      "new_horizons",
    ]);
    const SATELLITE_CATEGORY_COLORS = {
      stations: "#62f2ff",
      visual: "#f4d77a",
      weather: "#75b8ff",
      "gps-ops": "#7ee2a8",
      geo: "#ff9fc9",
      science: "#c8b3ff",
    };
    const SATELLITE_CATEGORY_LABELS = {
      stations: "Crewed stations and related vehicles",
      visual: "Bright visual-observation catalog",
      weather: "Meteorological and Earth-observation spacecraft",
      "gps-ops": "Operational GPS navigation constellation",
      geo: "Geosynchronous-region catalog",
      science: "Scientific research spacecraft",
    };
    const SATELLITE_OWNER_KIND_LABELS = {
      country: "single-country owner/source",
      joint_program: "joint-country program",
      organization: "international or commercial organization",
      historical_region: "historical or regional attribution",
      unknown: "unknown or unmapped",
    };
    const NATURAL_SATELLITE_PARENT = new Map(Object.entries({
      moon: "earth",
      phobos: "mars",
      deimos: "mars",
      io: "jupiter",
      europa: "jupiter",
      ganymede: "jupiter",
      callisto: "jupiter",
      mimas: "saturn",
      enceladus: "saturn",
      tethys: "saturn",
      dione: "saturn",
      rhea: "saturn",
      titan: "saturn",
      hyperion: "saturn",
      iapetus: "saturn",
      ariel: "uranus",
      umbriel: "uranus",
      titania: "uranus",
      oberon: "uranus",
      miranda: "uranus",
      triton: "neptune",
      nereid: "neptune",
    }));

    function clamp(value, min, max) {
      return Math.min(max, Math.max(min, value));
    }

    function km(value) {
      if (value === null || value === undefined) return "not available";
      return `${Math.round(value).toLocaleString()} km`;
    }

    function vector(position) {
      return `(${Math.round(position.x_km).toLocaleString()}, ${Math.round(position.y_km).toLocaleString()}, ${Math.round(position.z_km).toLocaleString()}) km`;
    }

    function velocity(value) {
      if (!value) return "not available";
      return `(${value.x_km_s.toFixed(3)}, ${value.y_km_s.toFixed(3)}, ${value.z_km_s.toFixed(3)}) km/s`;
    }

    function escapeHtml(value) {
      return String(value ?? "").replace(/[&<>"']/g, (character) => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;",
      })[character]);
    }

    function formatAcceleration(kmPerSecondSquared) {
      if (!Number.isFinite(kmPerSecondSquared)) return "not available";
      const metersPerSecondSquared = kmPerSecondSquared * 1000;
      return `${kmPerSecondSquared.toExponential(4)} km/s^2 (${metersPerSecondSquared.toExponential(4)} m/s^2)`;
    }

    function motionMetrics(object) {
      if (isFixedReference(object)) return null;
      const velocityVector = object.state_vector.velocity_km_s;
      if (!velocityVector) return null;
      const vx = Number(velocityVector.x_km_s);
      const vy = Number(velocityVector.y_km_s);
      const vz = Number(velocityVector.z_km_s);
      const speedKmS = Math.hypot(vx, vy, vz);
      if (!Number.isFinite(speedKmS) || speedKmS <= 1e-12) return null;

      const position = object.state_vector.position_km;
      const px = Number(position.x_km);
      const py = Number(position.y_km);
      const pz = Number(position.z_km);
      const radiusKm = Math.hypot(px, py, pz);
      const radialSpeedKmS = radiusKm > 0 ? (px * vx + py * vy + pz * vz) / radiusKm : null;
      const tangentialSpeedKmS = radialSpeedKmS === null
        ? null
        : Math.sqrt(Math.max(0, speedKmS * speedKmS - radialSpeedKmS * radialSpeedKmS));

      return {
        speedKmS,
        unit: { x: vx / speedKmS, y: vy / speedKmS, z: vz / speedKmS },
        longitudeDeg: normalize360(Math.atan2(vy, vx) * 180 / Math.PI),
        latitudeDeg: Math.asin(clamp(vz / speedKmS, -1, 1)) * 180 / Math.PI,
        radialSpeedKmS,
        tangentialSpeedKmS,
      };
    }

    function objectFolderName(object) {
      if (OBJECT_FOLDER_BY_ID.has(object.object_id)) return OBJECT_FOLDER_BY_ID.get(object.object_id);
      if (object.object_type === "spacecraft") return "Outbound spacecraft";
      if (["dwarf_planet", "small_body"].includes(object.object_type)) return "Asteroids and dwarf planets";
      return "Other objects";
    }

    function objectSystemRoot(object) {
      return DISTANT_STELLAR_SYSTEM_IDS.has(object.object_id) ? "Alpha Centauri System" : "Solar System";
    }

    function isNestedSystemFolder(folderName) {
      return folderName.endsWith(" system") && !["Solar primary", "System reference", "Outbound spacecraft", "Asteroids and dwarf planets", "Other objects"].includes(folderName);
    }

    function systemLabelFromFolder(folderName) {
      return folderName.replace(/ system$/i, "");
    }

    function isDistantStellarSystem(object) {
      return DISTANT_STELLAR_SYSTEM_IDS.has(object.object_id);
    }

    function isOutboundSpacecraft(object) {
      return OUTBOUND_SPACECRAFT_IDS.has(object.object_id);
    }

    function drawPriority(object) {
      if (object.object_id === selectedId) return 90;
      if (object.object_type === "star") return object.object_id === "sun" ? 80 : 70;
      if (object.object_type === "planet") return 60;
      if (object.object_type === "spacecraft") return 50;
      if (object.object_type === "dwarf_planet") return 45;
      if (object.object_type === "moon") return 35;
      if (object.object_type === "small_body") return 25;
      return 10;
    }

    function folderSortIndex(folderName) {
      const index = OBJECT_FOLDER_ORDER.indexOf(folderName);
      return index === -1 ? OBJECT_FOLDER_ORDER.length : index;
    }

    function distanceBetweenObjectsKm(origin, destination) {
      const left = origin.state_vector.position_km;
      const right = destination.state_vector.position_km;
      return Math.hypot(left.x_km - right.x_km, left.y_km - right.y_km, left.z_km - right.z_km);
    }

    function formatDuration(seconds) {
      if (!Number.isFinite(seconds) || seconds < 0) return "not available";
      const minutes = seconds / 60;
      const hours = minutes / 60;
      const days = hours / 24;
      const years = days / 365.25;
      if (years >= 1) return `${years.toFixed(2)} years (${Math.round(days).toLocaleString()} days)`;
      if (days >= 1) return `${days.toFixed(2)} days (${hours.toFixed(1)} hours)`;
      if (hours >= 1) return `${hours.toFixed(2)} hours`;
      if (minutes >= 1) return `${minutes.toFixed(2)} minutes`;
      return `${seconds.toFixed(1)} seconds`;
    }

    function renderTransitOptions() {
      if (!objects.length) return;
      const previousOrigin = transitOriginInput.value || "earth";
      const previousDestination = transitDestinationInput.value || "mars";
      const options = orderedObjects().filter(object => !isFixedReference(object)).map((object) => `<option value="${escapeHtml(object.object_id)}">${escapeHtml(bodyName(object.object_id, object.name))}</option>`).join("");
      transitOriginInput.innerHTML = options;
      transitDestinationInput.innerHTML = options;
      transitOriginInput.value = objects.some((object) => object.object_id === previousOrigin) ? previousOrigin : objects[0].object_id;
      transitDestinationInput.value = objects.some((object) => object.object_id === previousDestination) ? previousDestination : (objects.find((object) => object.object_id !== transitOriginInput.value)?.object_id || objects[0].object_id);
    }

    function renderTransitEstimate() {
      if (!objects.length) {
        uiText(transitResult, "Load objects to estimate transit time.");
        return;
      }
      const origin = objects.find((object) => object.object_id === transitOriginInput.value);
      const destination = objects.find((object) => object.object_id === transitDestinationInput.value);
      const speedKmS = Number(transitSpeedInput.value);
      if (!origin || !destination || isFixedReference(origin) || isFixedReference(destination)) {
        uiText(transitResult, "Choose an origin and destination.");
        return;
      }
      if (origin.object_id === destination.object_id) {
        uiText(transitResult, "Origin and destination are the same object.");
        return;
      }
      if (!Number.isFinite(speedKmS) || speedKmS <= 0) {
        uiText(transitResult, "Enter a positive speed in km/s.");
        return;
      }
      const distanceKm = distanceBetweenObjectsKm(origin, destination);
      const halfDistanceKm = distanceKm / 2;
      const accelerationKmS2 = speedKmS * speedKmS / distanceKm;
      const halfSeconds = distanceKm / speedKmS;
      const totalSeconds = halfSeconds * 2;
      transitResult.innerHTML = `Current straight-line separation: <strong>${km(distanceKm)}</strong><br data-i18n="">Accelerating half: ${km(halfDistanceKm)} in ${formatDuration(halfSeconds)}, reaching ${speedKmS.toLocaleString()} km/s.<br data-i18n="">Midpoint flip and braking half: ${km(halfDistanceKm)} in ${formatDuration(halfSeconds)}.<br data-i18n="">Implied constant acceleration magnitude: ${formatAcceleration(accelerationKmS2)}.<br data-i18n="">Total idealized time, rest-to-rest: <strong>${formatDuration(totalSeconds)}</strong>.<br><span class="warning" data-i18n="">This first-pass estimate freezes both endpoints and ignores gravity, orbital interception, fuel, and relativistic effects.</span>`;
    }

    function loadCustomOrder() {
      try {
        const parsed = JSON.parse(localStorage.getItem(CUSTOM_ORDER_KEY) || "[]");
        return Array.isArray(parsed) ? parsed : [];
      } catch {
        return [];
      }
    }

    function saveSortPreferences() {
      localStorage.setItem(SORT_MODE_KEY, sortMode);
      localStorage.setItem(CUSTOM_ORDER_KEY, JSON.stringify(customOrder));
    }

    function defaultOrderedObjects() {
      return [...objects].sort((a, b) => a.sort_order - b.sort_order || a.name.localeCompare(b.name));
    }

    function ensureCustomOrder() {
      const defaultIds = defaultOrderedObjects().map((object) => object.object_id);
      const knownIds = new Set(defaultIds);
      customOrder = [
        ...customOrder.filter((objectId) => knownIds.has(objectId)),
        ...defaultIds.filter((objectId) => !customOrder.includes(objectId)),
      ];
      saveSortPreferences();
    }

    function orderedObjects() {
      if (sortMode === "alpha") return [...objects].sort((a, b) => a.name.localeCompare(b.name));
      if (sortMode === "custom") {
        ensureCustomOrder();
        const orderIndex = new Map(customOrder.map((objectId, index) => [objectId, index]));
        return [...objects].sort((a, b) => (orderIndex.get(a.object_id) ?? 9999) - (orderIndex.get(b.object_id) ?? 9999));
      }
      return defaultOrderedObjects();
    }

    function moveCustomObject(draggedId, targetId) {
      if (draggedId === targetId) return;
      ensureCustomOrder();
      const withoutDragged = customOrder.filter((objectId) => objectId !== draggedId);
      const targetIndex = withoutDragged.indexOf(targetId);
      if (targetIndex === -1) return;
      withoutDragged.splice(targetIndex, 0, draggedId);
      customOrder = withoutDragged;
      saveSortPreferences();
      renderList();
    }

    function normalize360(value) {
      return ((value % 360) + 360) % 360;
    }

    function subtractPosition(left, right) {
      return { x: left.x_km - right.x_km, y: left.y_km - right.y_km, z: left.z_km - right.z_km };
    }

    function dot(left, right) {
      return left.x * right.x + left.y * right.y + left.z * right.z;
    }

    function magnitude(value) {
      return Math.hypot(value.x, value.y, value.z);
    }

    function lunarPhase() {
      const sun = objects.find((object) => object.object_id === "sun");
      const earth = objects.find((object) => object.object_id === "earth");
      const moon = objects.find((object) => object.object_id === "moon");
      if (!sun || !earth || !moon || isFixedReference(moon)) return null;

      const sunPosition = sun.state_vector.position_km;
      const earthPosition = earth.state_vector.position_km;
      const moonPosition = moon.state_vector.position_km;
      const moonToSun = subtractPosition(sunPosition, moonPosition);
      const moonToEarth = subtractPosition(earthPosition, moonPosition);
      const denominator = magnitude(moonToSun) * magnitude(moonToEarth);
      if (!denominator) return null;

      const phaseAngle = Math.acos(clamp(dot(moonToSun, moonToEarth) / denominator, -1, 1));
      const illuminatedFraction = (1 + Math.cos(phaseAngle)) / 2;
      const geocentricMoon = subtractPosition(moonPosition, earthPosition);
      const geocentricSun = subtractPosition(sunPosition, earthPosition);
      const moonLongitude = Math.atan2(geocentricMoon.y, geocentricMoon.x) * 180 / Math.PI;
      const sunLongitude = Math.atan2(geocentricSun.y, geocentricSun.x) * 180 / Math.PI;
      const elongation = normalize360(moonLongitude - sunLongitude);
      const ageDays = elongation / 360 * 29.530588853;
      const phaseName = phaseNameFromElongation(elongation);
      return { phaseName, illuminatedFraction, elongation, ageDays };
    }

    function phaseNameFromElongation(elongation) {
      if (elongation < 22.5 || elongation >= 337.5) return "New Moon";
      if (elongation < 67.5) return "Waxing Crescent";
      if (elongation < 112.5) return "First Quarter";
      if (elongation < 157.5) return "Waxing Gibbous";
      if (elongation < 202.5) return "Full Moon";
      if (elongation < 247.5) return "Waning Gibbous";
      if (elongation < 292.5) return "Last Quarter";
      return "Waning Crescent";
    }

    function resize() {
      const rect = canvas.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0) return;
      const nextViewport = {widthPx:canvas.clientWidth, heightPx:canvas.clientHeight};
      Object.assign(camera, resizeViewportPan(camera, canvasViewport, nextViewport));
      canvasViewport = nextViewport;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvasPixelRatio = dpr;
      const width = Math.max(1, Math.floor(rect.width * dpr));
      const height = Math.max(1, Math.floor(rect.height * dpr));
      for (const layer of [sceneLayerCanvas, canvas]) {
        if (layer.width !== width) layer.width = width;
        if (layer.height !== height) layer.height = height;
      }
      sceneContext.setTransform(dpr, 0, 0, dpr, 0, 0);
      annotationContext.setTransform(dpr, 0, 0, dpr, 0, 0);
      draw();
    }

    function scheduleResize() {
      if (resizeFrame !== null) return;
      resizeFrame = requestAnimationFrame(() => { resizeFrame = null; resize(); });
    }

    function watchDisplayDensity() {
      const query = window.matchMedia(`(resolution: ${window.devicePixelRatio || 1}dppx)`);
      query.addEventListener("change", () => {
        scheduleResize();
        watchDisplayDensity();
      }, {once:true});
    }

    function worldFor(object) {
      return worldForPosition(object.display_position_km || object.state_vector.position_km);
    }

    function worldForPosition(position) {
      return { x: position.x_km / AU_KM, y: position.y_km / AU_KM, z: position.z_km / AU_KM };
    }

    function rebuildOrbitTrailGeometryCache() {
      orbitTrailWorldCache = orbitTrails.flatMap((trail) => {
        const originObject = trail.origin_object_id
          ? objectIndex.get(trail.origin_object_id)
          : null;
        if (trail.origin_object_id && !originObject) return [];
        const originWorld = originObject ? worldFor(originObject) : VIEW_CENTER_WORLD;
        const points = trail.points.map((point) => {
          const relative = worldForPosition(point.position_km);
          return {
            x: originWorld.x + relative.x,
            y: originWorld.y + relative.y,
            z: originWorld.z + relative.z,
          };
        });
        const maxRadiusAu = Math.max(
          0,
          ...points.map((point) => Math.hypot(point.x, point.y, point.z)),
        );
        return [{ trail, points, maxRadiusAu }];
      });
    }

    function satelliteById(objectId) {
      return satelliteIndex.get(objectId) || null;
    }

    function worldForSatellite(satellite) {
      const earth = objectIndex.get("earth");
      if (!earth || !satellite) return null;
      const earthWorld = worldFor(earth);
      return {
        x: earthWorld.x + satellite.position_km.x_km / AU_KM,
        y: earthWorld.y + satellite.position_km.y_km / AU_KM,
        z: earthWorld.z + satellite.position_km.z_km / AU_KM,
      };
    }

    function rebuildSatelliteGeometryCaches() {
      satelliteIndex = new Map(satellites.map((satellite) => [satellite.object_id, satellite]));
      satelliteLabelWidthCache = new Map();
      const earth = objectIndex.get("earth");
      if (!earth) {
        satelliteWorldCache = [];
        satelliteTrackWorldCache = [];
        satelliteLayerRadiusAu = 0;
        return;
      }
      const earthWorld = worldFor(earth);
      satelliteLayerRadiusAu = 0;
      satelliteWorldCache = satellites.map((satellite) => {
        const relative = {
          x: satellite.position_km.x_km / AU_KM,
          y: satellite.position_km.y_km / AU_KM,
          z: satellite.position_km.z_km / AU_KM,
        };
        satelliteLayerRadiusAu = Math.max(satelliteLayerRadiusAu, Math.hypot(relative.x, relative.y, relative.z));
        return {
          satellite,
          world: {
            x: earthWorld.x + relative.x,
            y: earthWorld.y + relative.y,
            z: earthWorld.z + relative.z,
          },
        };
      });
      satelliteTrackWorldCache = satelliteTracks.map((track) => {
        const points = track.points.map((point) => {
          const relative = {
            x: point.position_km.x_km / AU_KM,
            y: point.position_km.y_km / AU_KM,
            z: point.position_km.z_km / AU_KM,
          };
          satelliteLayerRadiusAu = Math.max(satelliteLayerRadiusAu, Math.hypot(relative.x, relative.y, relative.z));
          return {
            x: earthWorld.x + relative.x,
            y: earthWorld.y + relative.y,
            z: earthWorld.z + relative.z,
          };
        });
        return { track, points };
      });
    }

    function satelliteLayerMayBeVisible(projection) {
      const earth = objectIndex.get("earth");
      if (!earth) return false;
      const earthPoint = projectWorld(worldFor(earth), projection);
      const radiusPx = Math.max(24, satelliteLayerRadiusAu * projection.unitsToPx);
      return !(
        earthPoint.x + radiusPx < -40
        || earthPoint.x - radiusPx > projection.width + 40
        || earthPoint.y + radiusPx < -40
        || earthPoint.y - radiusPx > projection.height + 40
      );
    }
    function selectedWorld() {
      const selected = objects.find((object) => object.object_id === selectedId);
      if (selected) return worldFor(selected);
      const satelliteWorld = worldForSatellite(satelliteById(selectedId));
      if (satelliteWorld) return satelliteWorld;
      const sun = objects.find((object) => object.object_id === "sun") || objects[0];
      return sun ? worldFor(sun) : VIEW_CENTER_WORLD;
    }

    function degToRad(value) {
      return (value * Math.PI) / 180;
    }

    function normalizeSignedDegrees(value) {
      return Math.round((((value + 180) % 360 + 360) % 360 - 180) * 10) / 10;
    }

    function cameraRotationComponents() {
      const key = `${camera.yaw}|${camera.pitch}|${camera.roll}`;
      if (cameraRotationCache.key === key) return cameraRotationCache;
      const yaw = degToRad(camera.yaw);
      const pitch = degToRad(camera.pitch);
      const roll = degToRad(camera.roll);
      cameraRotationCache = {
        key,
        cy: Math.cos(yaw),
        sy: Math.sin(yaw),
        cp: Math.cos(pitch),
        sp: Math.sin(pitch),
        cr: Math.cos(roll),
        sr: Math.sin(roll),
      };
      return cameraRotationCache;
    }

    function rotateRelative(relative) {
      const rotation = cameraRotationComponents();
      const x1 = relative.x * rotation.cy - relative.y * rotation.sy;
      const y1 = relative.x * rotation.sy + relative.y * rotation.cy;
      const y2 = y1 * rotation.cp - relative.z * rotation.sp;
      const z2 = y1 * rotation.sp + relative.z * rotation.cp;
      return {
        x: x1 * rotation.cr - y2 * rotation.sr,
        y: x1 * rotation.sr + y2 * rotation.cr,
        z: z2,
      };
    }

    function inverseRotateRelative(relative) {
      const rotation = cameraRotationComponents();
      const x1 = relative.x * rotation.cr + relative.y * rotation.sr;
      const y1 = -relative.x * rotation.sr + relative.y * rotation.cr;
      const y2 = y1 * rotation.cp + relative.z * rotation.sp;
      const z2 = -y1 * rotation.sp + relative.z * rotation.cp;
      return {
        x: x1 * rotation.cy + y2 * rotation.sy,
        y: -x1 * rotation.sy + y2 * rotation.cy,
        z: z2,
      };
    }
    function lunarNormalFromLatLon(latDegrees, lonEastDegrees) {
      const lat = degToRad(latDegrees);
      const lon = degToRad(normalizeLon180(lonEastDegrees));
      const cosLat = Math.cos(lat);
      return {
        x: cosLat * Math.sin(lon),
        y: Math.sin(lat),
        z: cosLat * Math.cos(lon),
      };
    }

    function moonSurfacePoint(point, latDegrees, lonEastDegrees) {
      const normal = lunarNormalFromLatLon(latDegrees, lonEastDegrees);
      const rotated = rotateRelative(normal);
      if (rotated.z <= 0) return null;
      return {
        x: point.x + rotated.x * point.visualRadius,
        y: point.y - rotated.y * point.visualRadius,
        visibility: rotated.z,
      };
    }

    function rotateWorld(world, pivot) {
      const rotated = rotateRelative({ x: world.x - pivot.x, y: world.y - pivot.y, z: world.z - pivot.z });
      return { x: pivot.x + rotated.x, y: pivot.y + rotated.y, z: pivot.z + rotated.z };
    }

    function getProjection() {
      const pivot = selectedWorld();
      const worldEntries = objects.map((object) => ({ object, world: worldFor(object) }));
      const scaleEntries = worldEntries.filter((entry) => (
        (!isDistantStellarSystem(entry.object) && !isOutboundSpacecraft(entry.object))
        || entry.object.object_id === selectedId
      ));
      const maxDistance = Math.max(
        0.05,
        ...scaleEntries.map((entry) => Math.hypot(entry.world.x - VIEW_CENTER_WORLD.x, entry.world.y - VIEW_CENTER_WORLD.y, entry.world.z - VIEW_CENTER_WORLD.z)),
      );
      const width = canvas.clientWidth;
      const height = canvas.clientHeight;
      const baseScale = viewportBaseScale(width, height);
      const unitsToPx = (baseScale / maxDistance) * camera.zoom;
      const rotatedCenter = rotateWorld(VIEW_CENTER_WORLD, pivot);
      return {
        width,
        height,
        pivot,
        rotatedCenter,
        worldEntries,
        maxDistance,
        unitsToPx,
        centerX: width / 2 + camera.x,
        centerY: height / 2 + camera.y,
      };
    }

    function projectWorld(world, projection) {
      const rotated = rotateWorld(world, projection.pivot);
      const relative = {
        x: rotated.x - projection.rotatedCenter.x,
        y: rotated.y - projection.rotatedCenter.y,
        z: rotated.z - projection.rotatedCenter.z,
      };
      return {
        x: projection.centerX + relative.x * projection.unitsToPx,
        y: projection.centerY - relative.y * projection.unitsToPx,
        depth: relative.z,
      };
    }

    function screenPointForObject(objectId) {
      if (!canvas.clientWidth || !canvas.clientHeight) return null;
      const object = objects.find((entry) => entry.object_id === objectId);
      if (object) return projectWorld(worldFor(object), getProjection());
      const satelliteWorld = worldForSatellite(satelliteById(objectId));
      return satelliteWorld ? projectWorld(satelliteWorld, getProjection()) : null;
    }

    function drawPolyline(points, projection, color, lineWidth, alpha, dash = []) {
      if (points.length < 2) return;
      ctx.save();
      ctx.strokeStyle = color;
      ctx.globalAlpha = alpha;
      ctx.lineWidth = lineWidth;
      if (dash.length) {
        // Clip before Canvas expands the dash pattern: distant guide rings can be millions of pixels long.
        strokeDashedPolylineInViewport(ctx, points.map(world => projectWorld(world, projection)),
          projection.width, projection.height, dash, Math.max(4, lineWidth * 2));
        ctx.restore();
        return;
      }
      ctx.setLineDash(dash);
      ctx.beginPath();
      points.forEach((world, index) => {
        const projected = projectWorld(world, projection);
        if (index === 0) ctx.moveTo(projected.x, projected.y);
        else ctx.lineTo(projected.x, projected.y);
      });
      ctx.stroke();
      ctx.restore();
    }

    function drawLightYearGrid(projection) {
      if (!showLightYearGrid || projection.maxDistance < LIGHT_YEAR_AU * 0.2) return;
      const extentLy = clamp(Math.ceil(projection.maxDistance / LIGHT_YEAR_AU) + 1, 2, 6);
      const extentAu = extentLy * LIGHT_YEAR_AU;
      const ticks = [];
      for (let tick = -extentLy; tick <= extentLy; tick += 1) ticks.push(tick * LIGHT_YEAR_AU);

      const gridAxes = [
        { color: "#6f91c2", points: (a, b) => [{ x: -extentAu, y: a, z: b }, { x: extentAu, y: a, z: b }] },
        { color: "#6aa6a0", points: (a, b) => [{ x: a, y: -extentAu, z: b }, { x: a, y: extentAu, z: b }] },
        { color: "#a48bb4", points: (a, b) => [{ x: a, y: b, z: -extentAu }, { x: a, y: b, z: extentAu }] },
      ];

      for (const axis of gridAxes) {
        ctx.save();
        ctx.strokeStyle = axis.color;
        ctx.globalAlpha = 0.075;
        ctx.lineWidth = 0.65;
        ctx.beginPath();
        for (const a of ticks) {
          for (const b of ticks) {
            const [startWorld, endWorld] = axis.points(a, b);
            const start = projectWorld(startWorld, projection);
            const end = projectWorld(endWorld, projection);
            ctx.moveTo(start.x, start.y);
            ctx.lineTo(end.x, end.y);
          }
        }
        ctx.stroke();
        ctx.restore();
      }

      drawPolyline([{ x: -extentAu, y: 0, z: 0 }, { x: extentAu, y: 0, z: 0 }], projection, "#7fa9e8", 1.4, 0.62);
      drawPolyline([{ x: 0, y: -extentAu, z: 0 }, { x: 0, y: extentAu, z: 0 }], projection, "#74c7bb", 1.4, 0.62);
      drawPolyline([{ x: 0, y: 0, z: -extentAu }, { x: 0, y: 0, z: extentAu }], projection, "#bd9ed1", 1.4, 0.62);

      const labels = [
        { text: "+X | 1 ly", world: { x: LIGHT_YEAR_AU, y: 0, z: 0 }, color: "#9fc2f4" },
        { text: "+Y | 1 ly", world: { x: 0, y: LIGHT_YEAR_AU, z: 0 }, color: "#9addd3" },
        { text: "+Z | 1 ly", world: { x: 0, y: 0, z: LIGHT_YEAR_AU }, color: "#d2b5e4" },
      ];
      ctx.save();
      ctx.font = "13px Times New Roman";
      for (const label of labels) {
        const point = projectWorld(label.world, projection);
        if (point.x < -80 || point.x > projection.width + 80 || point.y < -30 || point.y > projection.height + 30) continue;
        ctx.fillStyle = label.color;
        ctx.fillText(label.text, point.x + 6, point.y - 6);
      }
      ctx.restore();
    }

    function traceLightYearShellCircle(radiusLy, plane, projection, sampleCount) {
      const radiusAu = radiusLy * LIGHT_YEAR_AU;
      for (let index = 0; index <= sampleCount; index += 1) {
        const angle = (index / sampleCount) * Math.PI * 2;
        const a = Math.cos(angle) * radiusAu;
        const b = Math.sin(angle) * radiusAu;
        const world = plane === "xy"
          ? { x: a, y: b, z: 0 }
          : plane === "xz"
            ? { x: a, y: 0, z: b }
            : { x: 0, y: a, z: b };
        const point = projectWorld(world, projection);
        if (index === 0) ctx.moveTo(point.x, point.y);
        else ctx.lineTo(point.x, point.y);
      }
    }

    function drawLightYearShells(projection) {
      if (!showLightYearShells || projection.unitsToPx <= 0) return;
      const sunPoint = projectWorld(VIEW_CENTER_WORLD, projection);
      const outsideX = sunPoint.x < 0 ? -sunPoint.x : sunPoint.x > projection.width ? sunPoint.x - projection.width : 0;
      const outsideY = sunPoint.y < 0 ? -sunPoint.y : sunPoint.y > projection.height ? sunPoint.y - projection.height : 0;
      const minVisibleRadiusAu = Math.hypot(outsideX, outsideY) / projection.unitsToPx;
      const cornerRadiiAu = [
        Math.hypot(sunPoint.x, sunPoint.y),
        Math.hypot(sunPoint.x - projection.width, sunPoint.y),
        Math.hypot(sunPoint.x, sunPoint.y - projection.height),
        Math.hypot(sunPoint.x - projection.width, sunPoint.y - projection.height),
      ].map((pixels) => pixels / projection.unitsToPx);
      const maxVisibleRadiusAu = Math.max(...cornerRadiiAu);
      if (!Number.isFinite(maxVisibleRadiusAu) || maxVisibleRadiusAu <= 0) return;

      const sunIsOnScreen = outsideX === 0 && outsideY === 0;
      const minimumShellPixels = projection.unitsToPx * LIGHT_YEAR_AU * 0.01;
      if (sunIsOnScreen && minimumShellPixels > Math.hypot(projection.width, projection.height) * 1.25) return;

      const minVisibleRadiusLy = minVisibleRadiusAu / LIGHT_YEAR_AU;
      const maxVisibleRadiusLy = maxVisibleRadiusAu / LIGHT_YEAR_AU;
      // Refinement stops at 0.01 ly. Subpixel-coincident shells are decimated for interaction speed.
      const intervalLy = projection.unitsToPx * LIGHT_YEAR_AU * 0.1 >= 70 ? 0.01 : 0.1;
      const firstIndex = Math.max(1, Math.floor(minVisibleRadiusLy / intervalLy) - 1);
      const lastIndex = Math.ceil(maxVisibleRadiusLy / intervalLy) + 1;
      const requestedCount = Math.max(0, lastIndex - firstIndex + 1);
      const stride = Math.max(1, Math.ceil(requestedCount / 600));
      const sampleCount = isInteracting ? 24 : 42;

      ctx.save();
      ctx.strokeStyle = "#8da4c7";
      ctx.globalAlpha = 0.115;
      ctx.lineWidth = 0.65;
      ctx.setLineDash([2, 5]);
      ctx.beginPath();
      for (let index = firstIndex; index <= lastIndex; index += stride) {
        const radiusLy = index * intervalLy;
        if (Math.abs(radiusLy - 1) < intervalLy * 0.25) continue;
        traceLightYearShellCircle(radiusLy, "xy", projection, sampleCount);
        traceLightYearShellCircle(radiusLy, "xz", projection, sampleCount);
        traceLightYearShellCircle(radiusLy, "yz", projection, sampleCount);
      }
      ctx.stroke();
      ctx.restore();

      if (minVisibleRadiusLy <= 1.02 && maxVisibleRadiusLy >= 0.98) {
        ctx.save();
        ctx.strokeStyle = "#f0d48c";
        ctx.globalAlpha = 0.72;
        ctx.lineWidth = 2.35;
        ctx.beginPath();
        traceLightYearShellCircle(1, "xy", projection, sampleCount * 2);
        traceLightYearShellCircle(1, "xz", projection, sampleCount * 2);
        traceLightYearShellCircle(1, "yz", projection, sampleCount * 2);
        ctx.stroke();
        const label = projectWorld({ x: LIGHT_YEAR_AU, y: 0, z: 0 }, projection);
        if (label.x >= -60 && label.x <= projection.width + 60 && label.y >= -20 && label.y <= projection.height + 20) {
          ctx.font = "bold 13px Times New Roman";
          ctx.lineWidth = 3;
          ctx.strokeStyle = "rgba(0,0,0,0.9)";
          ctx.strokeText("1.0 ly", label.x + 6, label.y - 6);
          ctx.fillStyle = "#f0d48c";
          ctx.fillText("1.0 ly", label.x + 6, label.y - 6);
        }
        ctx.restore();
      }
    }
    function ringPoints(radiusAu, sampleCount = 192) {
      const points = [];
      for (let index = 0; index <= sampleCount; index += 1) {
        const angle = (index / sampleCount) * Math.PI * 2;
        points.push({ x: Math.cos(angle) * radiusAu, y: Math.sin(angle) * radiusAu, z: 0 });
      }
      return points;
    }


    function radialLayerMayBeVisible(center, radiusAu, projection, margin = 80) {
      const point = projectWorld(center, projection);
      const radiusPx = radiusAu * projection.unitsToPx;
      return !(
        point.x + radiusPx < -margin
        || point.x - radiusPx > projection.width + margin
        || point.y + radiusPx < -margin
        || point.y - radiusPx > projection.height + margin
      );
    }

    function drawAsteroidBelt(projection) {
      if (!showAsteroidBelt || !asteroidBelt) return;
      const inner = Number(asteroidBelt.inner_radius_au);
      const outer = Number(asteroidBelt.outer_radius_au);
      if (!Number.isFinite(inner) || !Number.isFinite(outer) || !radialLayerMayBeVisible(VIEW_CENTER_WORLD, outer, projection)) return;
      drawPolyline(ringPoints(inner, 256), projection, "#8c7650", 1, 0.20, [2, 10]);
      drawPolyline(ringPoints((inner + outer) / 2, 320), projection, "#b0915d", 1, 0.12, [1, 12]);
      drawPolyline(ringPoints(outer, 256), projection, "#8c7650", 1, 0.20, [2, 10]);

      ctx.save();
      ctx.fillStyle = "#c9aa72";
      const particleStep = isInteracting ? 2 : 1;
      for (let index = 0; index < asteroidBeltWorldCache.length; index += particleStep) {
        const entry = asteroidBeltWorldCache[index];
        const projected = projectWorld(entry.world, projection);
        if (projected.x < -4 || projected.x > projection.width + 4 || projected.y < -4 || projected.y > projection.height + 4) continue;
        const alpha = clamp(entry.weight * 0.42, 0.06, 0.42);
        const size = camera.zoom > 75 ? 1.5 : 1;
        ctx.globalAlpha = alpha;
        ctx.fillRect(projected.x - size / 2, projected.y - size / 2, size, size);
      }
      ctx.restore();
    }

    function drawDistanceGuides(projection) {
      const guideObjects = objects.filter((object) => !isDistantStellarSystem(object) && ["planet", "dwarf_planet", "small_body"].includes(object.object_type));
      for (const object of guideObjects) {
        const world = worldFor(object);
        const radius = Math.hypot(world.x, world.y);
        if (!Number.isFinite(radius) || radius <= 0.001 || !radialLayerMayBeVisible(VIEW_CENTER_WORLD, radius, projection)) continue;
        const samples = isInteracting ? 96 : 192;
        drawPolyline(ringPoints(radius, samples), projection, object.display_color_hex, 1, object.object_id === selectedId ? 0.26 : 0.11, [4, 8]);
      }
    }

    function trajectorySampleStep() {
      // Rotation exposes long chords immediately, so retain every sampled point.
      return isInteracting && drag?.mode !== "rotate" ? 3 : 1;
    }

    function drawOrbitTrails(projection) {
      const sampleStep = trajectorySampleStep();
      for (const entry of orbitTrailWorldCache) {
        if (!radialLayerMayBeVisible(VIEW_CENTER_WORLD, entry.maxRadiusAu, projection)) continue;
        const object = objectIndex.get(entry.trail.object_id);
        const color = object ? object.display_color_hex : "#9ebcff";
        const points = sampleStep === 1
          ? entry.points
          : entry.points.filter((_point, index) => index % sampleStep === 0 || index === entry.points.length - 1);
        drawPolyline(points, projection, color, entry.trail.object_id === selectedId ? 2.2 : 1.2, entry.trail.object_id === selectedId ? 0.62 : 0.30);
      }
    }
    function drawEarthMoonLink(projection) {
      const earth = objects.find((object) => object.object_id === "earth");
      const moon = objects.find((object) => object.object_id === "moon");
      if (!earth || !moon) return;
      drawPolyline([worldFor(earth), worldFor(moon)], projection, "rgba(213,215,221,0.72)", 1.4, 1, [2, 4]);
    }

    function drawNaturalSatelliteLinks(projection) {
      for (const [satelliteId, parentId] of NATURAL_SATELLITE_PARENT.entries()) {
        if (satelliteId === "moon") continue;
        const satellite = objects.find((object) => object.object_id === satelliteId);
        const parent = objects.find((object) => object.object_id === parentId);
        if (!satellite || !parent) continue;
        const highlighted = selectedId === satelliteId || selectedId === parentId;
        if (!highlighted && camera.zoom < 180) continue;
        drawPolyline([worldFor(parent), worldFor(satellite)], projection, satellite.display_color_hex, highlighted ? 1.3 : 0.8, highlighted ? 0.72 : 0.28, [2, 5]);
      }
    }

    function satelliteWorlds() {
      return showSatellites ? satelliteWorldCache : [];
    }


    function prepareMoonGpuTexture() {
      moonGpuTextureCanvas.width = 4096;
      moonGpuTextureCanvas.height = 2048;
      moonGpuTextureContext.drawImage(moonTextureImage, 0, 0, moonGpuTextureCanvas.width, moonGpuTextureCanvas.height);
      return moonGpuTextureCanvas;
    }

    function releaseMoonGpuStagingMemory() {
      moonGpuTextureCanvas.width = 1;
      moonGpuTextureCanvas.height = 1;
      moonTextureImage.onload = null;
      moonTextureImage.onerror = null;
      moonTextureImage = null;
    }

    function prepareMoonCpuTexture() {
      moonTextureWidth = 2048;
      moonTextureHeight = 1024;
      moonTextureCanvas.width = moonTextureWidth;
      moonTextureCanvas.height = moonTextureHeight;
      moonTextureContext.drawImage(moonTextureImage, 0, 0, moonTextureWidth, moonTextureHeight);
      moonTextureData = moonTextureContext.getImageData(0, 0, moonTextureWidth, moonTextureHeight).data;
    }

    function loadMoonTexture() {
      moonTextureImage.onload = () => {
        moonTextureReady = true;
        moonTextureFailed = false;
        const uploadedToGpu = moonWebGlRenderer?.setTexture(prepareMoonGpuTexture()) ?? false;
        if (uploadedToGpu) {
          releaseMoonGpuStagingMemory();
        } else {
          prepareMoonCpuTexture();
        }
        moonSphereCache = { key: "", canvas: null };
        draw();
      };
      moonTextureImage.onerror = () => {
        moonTextureReady = false;
        moonTextureFailed = true;
        console.warn("Moon texture unavailable; using fallback material.");
        draw();
      };
      moonTextureImage.src = "/assets/moon/textures/moon_color_8k.webp";
    }

    function prepareMoonSearchRecords(features) {
      return features
        .map((feature, index) => {
          const properties = feature?.properties || {};
          const name = String(properties.clean_name || properties.name || "").trim();
          const lon = normalizeLon180(properties.lon_east ?? feature?.geometry?.coordinates?.[0]);
          const lat = Number(properties.lat_planetocentric ?? feature?.geometry?.coordinates?.[1]);
          const diameterKm = Number(properties.diameter_km || 0);
          const approvalStatus = String(properties.approval_status || "");
          const type = String(properties.type || "Lunar feature");
          if (!name || lon === null || !Number.isFinite(lat) || !approvalStatus.toLowerCase().includes("adopted")) {
            return null;
          }
          return {
            id: `moon-feature-${index}`,
            name,
            type,
            diameterKm: Number.isFinite(diameterKm) ? Math.max(0, diameterKm) : 0,
            lon,
            lat,
            normal: lunarNormalFromLatLon(lat, lon),
            approvalStatus,
            approvalDate: String(properties.approval_date || ""),
            origin: String(properties.origin || ""),
            quadName: String(properties.quad_name || ""),
            link: String(properties.link || ""),
            sourceAuthority: String(properties.source_authority || "USGS/IAU Gazetteer of Planetary Nomenclature"),
            searchText: `${name} ${type} ${properties.quad_name || ""} Moon lunar feature`,
          };
        })
        .filter(Boolean);
    }

    function prepareMoonLabelRecords(features) {
      return features
        .filter((feature) => feature?.properties?.name && isPriorityMoonFeature(feature))
        .map((feature) => {
          const properties = feature.properties || {};
          const lon = normalizeLon180(properties.lon_east ?? feature.geometry?.coordinates?.[0]);
          const lat = Number(properties.lat_planetocentric ?? feature.geometry?.coordinates?.[1]);
          return {
            name: String(properties.clean_name || properties.name),
            diameterKm: Number(properties.diameter_km || 0),
            lon,
            lat,
            normal: lon === null || !Number.isFinite(lat) ? null : lunarNormalFromLatLon(lat, lon),
          };
        })
        .filter((record) => record.normal && Number.isFinite(record.diameterKm))
        .sort((left, right) => right.diameterKm - left.diameterKm);
    }

    async function loadMoonLabels() {
      moonLabelsLoading = true;
      moonLabelsFailed = false;
      updateSearchStatus();
      try {
        const payload = await fetchJson("/assets/moon/labels/moon_iau_features.geojson");
        const features = Array.isArray(payload.features) ? payload.features : [];
        moonLabelRecords = prepareMoonLabelRecords(features);
        moonSearchRecords = prepareMoonSearchRecords(features);
        moonLabelsLoading = false;
        moonLabelsFailed = false;
        moonLabelLayoutCache = { key: "", candidates: [], maxLabels: 0 };
        rebuildUniversalSearchCandidates();
        renderUniversalSearchResults();
        draw();
      } catch (error) {
        moonLabelRecords = [];
        moonSearchRecords = [];
        moonLabelsLoading = false;
        moonLabelsFailed = true;
        moonLabelLayoutCache = { key: "", candidates: [], maxLabels: 0 };
        rebuildUniversalSearchCandidates();
        renderUniversalSearchResults();
        console.warn("Moon labels unavailable; continuing without lunar labels.", error);
      }
    }

    function normalizeLon180(value) {
      const numeric = Number(value);
      if (!Number.isFinite(numeric)) return null;
      return ((numeric + 180) % 360 + 360) % 360 - 180;
    }

    function bodyVisualRadius(point) {
      if (point.object.object_id !== selectedId) return point.radius;
      if (camera.zoom < 450) return point.radius;
      if (point.object.object_id === "moon") {
        return clamp(Math.sqrt(camera.zoom) * 5.4, 24, 1800);
      }
      if (point.object.object_type === "moon") {
        return clamp(Math.sqrt(camera.zoom) * 2.2, 16, 520);
      }
      if (["planet", "dwarf_planet", "small_body", "spacecraft"].includes(point.object.object_type)) {
        return clamp(Math.sqrt(camera.zoom) * 2.2, 16, 700);
      }
      return point.radius;
    }
    function requestDraw() {
      if (redrawFrame !== null) return;
      redrawFrame = requestAnimationFrame(() => {
        redrawFrame = null;
        draw();
      });
    }

    function compileMoonShader(gl, type, source, label) {
      const shader = gl.createShader(type);
      if (!shader) throw new Error("Could not create Moon " + label + " shader.");
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
        const message = gl.getShaderInfoLog(shader) || "unknown compile error";
        gl.deleteShader(shader);
        throw new Error("Moon " + label + " shader failed: " + message);
      }
      return shader;
    }

    function createMoonWebGlRenderer() {
      try {
        const gl = moonLayerCanvas.getContext("webgl", {
          alpha: true,
          antialias: false,
          depth: false,
          premultipliedAlpha: false,
          preserveDrawingBuffer: false,
        });
        if (!gl) {
          console.warn("WebGL unavailable; Moon will use the CPU fallback renderer.");
          return null;
        }

        const vertexShader = compileMoonShader(gl, gl.VERTEX_SHADER, `
          attribute vec3 a_position;
          attribute vec2 a_uv;

          uniform vec2 u_resolution;
          uniform vec2 u_center;
          uniform float u_radius;
          uniform float u_cy;
          uniform float u_sy;
          uniform float u_cp;
          uniform float u_sp;
          uniform float u_cr;
          uniform float u_sr;

          varying vec2 v_uv;
          varying vec3 v_local_normal;
          varying float v_view_z;

          vec3 rotateNormal(vec3 value) {
            float x1 = value.x * u_cy - value.y * u_sy;
            float y1 = value.x * u_sy + value.y * u_cy;
            float y2 = y1 * u_cp - value.z * u_sp;
            float z2 = y1 * u_sp + value.z * u_cp;
            return vec3(
              x1 * u_cr - y2 * u_sr,
              x1 * u_sr + y2 * u_cr,
              z2
            );
          }

          void main() {
            vec3 rotated = rotateNormal(a_position);
            vec2 topLeft = vec2(
              u_center.x + rotated.x * u_radius,
              u_center.y - rotated.y * u_radius
            );
            vec2 clip = vec2(
              topLeft.x / u_resolution.x * 2.0 - 1.0,
              1.0 - topLeft.y / u_resolution.y * 2.0
            );
            gl_Position = vec4(clip, -rotated.z, 1.0);
            v_uv = a_uv;
            v_local_normal = a_position;
            v_view_z = rotated.z;
          }
        `, "vertex");

        const fragmentShader = compileMoonShader(gl, gl.FRAGMENT_SHADER, `
          precision mediump float;

          uniform sampler2D u_texture;
          uniform float u_use_texture;

          varying vec2 v_uv;
          varying vec3 v_local_normal;
          varying float v_view_z;

          void main() {
            vec3 baseColor = vec3(0.6196, 0.6275, 0.6196);
            if (u_use_texture > 0.5) baseColor = texture2D(u_texture, v_uv).rgb;

            float limbShade = 0.42 + 0.58 * pow(max(v_view_z, 0.0), 0.55);
            float lightAmount = clamp(
              0.4 * v_local_normal.x + 0.25 * v_local_normal.y + 0.9 * v_local_normal.z,
              0.0,
              1.0
            );
            float lightShade = 0.86 + 0.14 * lightAmount;
            gl_FragColor = vec4(baseColor * limbShade * lightShade, 1.0);
          }
        `, "fragment");

        const program = gl.createProgram();
        if (!program) throw new Error("Could not create Moon shader program.");
        gl.attachShader(program, vertexShader);
        gl.attachShader(program, fragmentShader);
        gl.linkProgram(program);
        gl.deleteShader(vertexShader);
        gl.deleteShader(fragmentShader);
        if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
          throw new Error("Moon shader link failed: " + (gl.getProgramInfoLog(program) || "unknown link error"));
        }

        // A tessellated sphere moves spherical mapping from every fragment to a bounded vertex set.
        const longitudeSegments = 64;
        const latitudeSegments = 32;
        const vertexStride = 5;
        const vertices = [];
        const indices = [];
        for (let latIndex = 0; latIndex <= latitudeSegments; latIndex += 1) {
          const latT = latIndex / latitudeSegments;
          const latitude = -Math.PI / 2 + latT * Math.PI;
          const cosLatitude = Math.cos(latitude);
          for (let lonIndex = 0; lonIndex <= longitudeSegments; lonIndex += 1) {
            const lonT = lonIndex / longitudeSegments;
            const longitude = -Math.PI + lonT * Math.PI * 2;
            vertices.push(
              cosLatitude * Math.sin(longitude),
              Math.sin(latitude),
              cosLatitude * Math.cos(longitude),
              lonT,
              1 - latT
            );
          }
        }
        for (let latIndex = 0; latIndex < latitudeSegments; latIndex += 1) {
          for (let lonIndex = 0; lonIndex < longitudeSegments; lonIndex += 1) {
            const first = latIndex * (longitudeSegments + 1) + lonIndex;
            const nextRow = first + longitudeSegments + 1;
            indices.push(first, first + 1, nextRow, first + 1, nextRow + 1, nextRow);
          }
        }

        const positionLocation = gl.getAttribLocation(program, "a_position");
        const uvLocation = gl.getAttribLocation(program, "a_uv");
        const textureLocation = gl.getUniformLocation(program, "u_texture");
        const useTextureLocation = gl.getUniformLocation(program, "u_use_texture");
        const resolutionLocation = gl.getUniformLocation(program, "u_resolution");
        const centerLocation = gl.getUniformLocation(program, "u_center");
        const radiusLocation = gl.getUniformLocation(program, "u_radius");
        const cyLocation = gl.getUniformLocation(program, "u_cy");
        const syLocation = gl.getUniformLocation(program, "u_sy");
        const cpLocation = gl.getUniformLocation(program, "u_cp");
        const spLocation = gl.getUniformLocation(program, "u_sp");
        const crLocation = gl.getUniformLocation(program, "u_cr");
        const srLocation = gl.getUniformLocation(program, "u_sr");

        const vertexBuffer = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, vertexBuffer);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(vertices), gl.STATIC_DRAW);
        const indexBuffer = gl.createBuffer();
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, indexBuffer);
        gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(indices), gl.STATIC_DRAW);

        const texture = gl.createTexture();
        gl.bindTexture(gl.TEXTURE_2D, texture);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([158, 160, 158, 255]));
        gl.generateMipmap(gl.TEXTURE_2D);

        let textureReady = false;
        let failed = false;

        function configureSurface() {
          // Changing a WebGL drawing-buffer size reallocates its compositor surface.
          // Keep it stable while dragging and resize only when the displayed canvas changes.
          const width = Math.max(1, Math.round(canvas.clientWidth));
          const height = Math.max(1, Math.round(canvas.clientHeight));
          if (moonLayerCanvas.width !== width || moonLayerCanvas.height !== height) {
            moonLayerCanvas.width = width;
            moonLayerCanvas.height = height;
          }
          gl.viewport(0, 0, width, height);
          return { width, height };
        }

        function clear() {
          if (failed) return;
          configureSurface();
          gl.disable(gl.SCISSOR_TEST);
          gl.clearColor(0, 0, 0, 0);
          gl.clear(gl.COLOR_BUFFER_BIT);
        }

        function setTexture(image) {
          if (failed) return false;
          try {
            gl.bindTexture(gl.TEXTURE_2D, texture);
            gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
            gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
            gl.generateMipmap(gl.TEXTURE_2D);
            if (gl.getError() !== gl.NO_ERROR) throw new Error("WebGL rejected the Moon texture.");
            textureReady = true;
            return true;
          } catch (error) {
            console.warn("Moon texture GPU upload failed; using CPU fallback.", error);
            return false;
          }
        }

        function render(point, radius, useTexture) {
          if (failed) return false;
          try {
            const { width, height } = configureSurface();
            const scaleX = width / Math.max(1, canvas.clientWidth);
            const scaleY = height / Math.max(1, canvas.clientHeight);
            const centerX = point.x * scaleX;
            const centerY = point.y * scaleY;
            const radiusPx = radius * Math.min(scaleX, scaleY);
            const left = Math.max(0, Math.floor(centerX - radiusPx - 2));
            const right = Math.min(width, Math.ceil(centerX + radiusPx + 2));
            const bottom = Math.max(0, Math.floor(height - (centerY + radiusPx) - 2));
            const top = Math.min(height, Math.ceil(height - (centerY - radiusPx) + 2));
            if (right <= left || top <= bottom) return true;


            const yaw = camera.yaw;
            const pitch = camera.pitch;
            const roll = camera.roll;


            gl.enable(gl.SCISSOR_TEST);
            gl.scissor(left, bottom, right - left, top - bottom);
            gl.enable(gl.CULL_FACE);
            gl.cullFace(gl.BACK);
            gl.frontFace(gl.CCW);
            gl.useProgram(program);
            gl.bindBuffer(gl.ARRAY_BUFFER, vertexBuffer);
            gl.enableVertexAttribArray(positionLocation);
            gl.vertexAttribPointer(positionLocation, 3, gl.FLOAT, false, vertexStride * 4, 0);
            gl.enableVertexAttribArray(uvLocation);
            gl.vertexAttribPointer(uvLocation, 2, gl.FLOAT, false, vertexStride * 4, 3 * 4);
            gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, indexBuffer);
            gl.activeTexture(gl.TEXTURE0);
            gl.bindTexture(gl.TEXTURE_2D, texture);
            gl.uniform1i(textureLocation, 0);
            gl.uniform1f(useTextureLocation, useTexture && textureReady ? 1 : 0);
            gl.uniform2f(resolutionLocation, width, height);
            gl.uniform2f(centerLocation, centerX, centerY);
            gl.uniform1f(radiusLocation, Math.max(1, radiusPx));
            const yawRadians = degToRad(yaw);
            const pitchRadians = degToRad(pitch);
            const rollRadians = degToRad(roll);
            gl.uniform1f(cyLocation, Math.cos(yawRadians));
            gl.uniform1f(syLocation, Math.sin(yawRadians));
            gl.uniform1f(cpLocation, Math.cos(pitchRadians));
            gl.uniform1f(spLocation, Math.sin(pitchRadians));
            gl.uniform1f(crLocation, Math.cos(rollRadians));
            gl.uniform1f(srLocation, Math.sin(rollRadians));
            gl.drawElements(gl.TRIANGLES, indices.length, gl.UNSIGNED_SHORT, 0);
            gl.disable(gl.CULL_FACE);
            gl.disable(gl.SCISSOR_TEST);
            return true;
          } catch (error) {
            failed = true;
            console.warn("Moon WebGL renderer failed; using CPU fallback.", error);
            return false;
          }
        }

        return { clear, render, setTexture };
      } catch (error) {
        console.warn("Moon WebGL initialization failed; using CPU fallback.", error);
        return null;
      }
    }
    function drawMoonOutline(point, radius) {
      ctx.save();
      ctx.strokeStyle = point.object.object_id === selectedId ? "#ffffff" : "rgba(230,235,245,0.55)";
      ctx.lineWidth = point.object.object_id === selectedId ? 2 : 1;
      ctx.beginPath();
      ctx.arc(point.x, point.y, radius, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    function drawMoonSurface(point, radius) {
      const gpuRendered = moonWebGlRenderer?.render(point, radius, showMoonTexture && moonTextureReady) ?? false;
      if (gpuRendered) return true;

      const sphereCanvas = renderMoonSphereCpu(radius);
      const diameter = radius * 2;
      const destinationX = point.x - radius;
      const destinationY = point.y - radius;
      const visibleLeft = Math.max(0, destinationX);
      const visibleTop = Math.max(0, destinationY);
      const visibleRight = Math.min(canvas.clientWidth, destinationX + diameter);
      const visibleBottom = Math.min(canvas.clientHeight, destinationY + diameter);
      if (visibleRight > visibleLeft && visibleBottom > visibleTop) {
        const sourceScaleX = sphereCanvas.width / diameter;
        const sourceScaleY = sphereCanvas.height / diameter;
        ctx.drawImage(
          sphereCanvas,
          (visibleLeft - destinationX) * sourceScaleX,
          (visibleTop - destinationY) * sourceScaleY,
          (visibleRight - visibleLeft) * sourceScaleX,
          (visibleBottom - visibleTop) * sourceScaleY,
          visibleLeft,
          visibleTop,
          visibleRight - visibleLeft,
          visibleBottom - visibleTop,
        );
      }
      drawMoonOutline(point, radius);
      return false;
    }
    function renderMoonSphereCpu(radius) {
      const maxSphereSize = isInteracting ? 256 : 640;
      const orientationStep = isInteracting ? 2 : 0.5;
      const size = Math.max(64, Math.min(maxSphereSize, Math.round(radius * 2)));
      const yawKey = Math.round(camera.yaw / orientationStep) * orientationStep;
      const pitchKey = Math.round(camera.pitch / orientationStep) * orientationStep;
      const rollKey = Math.round(camera.roll / orientationStep) * orientationStep;
      const key = `${size}|${yawKey.toFixed(1)}|${pitchKey.toFixed(1)}|${rollKey.toFixed(1)}|${showMoonTexture && moonTextureReady}|${isInteracting}`;
      if (moonSphereCache.key === key && moonSphereCache.canvas) return moonSphereCache.canvas;

      const sphereCanvas = document.createElement("canvas");
      sphereCanvas.width = size;
      sphereCanvas.height = size;
      const sphereContext = sphereCanvas.getContext("2d");
      const image = sphereContext.createImageData(size, size);
      const output = image.data;
      const half = size / 2;
      const textureAvailable = showMoonTexture && moonTextureReady && moonTextureData;

      for (let py = 0; py < size; py += 1) {
        const screenY = -((py + 0.5 - half) / half);
        for (let px = 0; px < size; px += 1) {
          const screenX = (px + 0.5 - half) / half;
          const radial = screenX * screenX + screenY * screenY;
          const outIndex = (py * size + px) * 4;
          if (radial > 1) {
            output[outIndex + 3] = 0;
            continue;
          }

          const screenZ = Math.sqrt(1 - radial);
          const normal = inverseRotateRelative({ x: screenX, y: screenY, z: screenZ });
          const lat = Math.asin(clamp(normal.y, -1, 1)) * 180 / Math.PI;
          const lon = Math.atan2(normal.x, normal.z) * 180 / Math.PI;
          const limbShade = 0.42 + 0.58 * Math.pow(screenZ, 0.55);
          const lightShade = 0.86 + 0.14 * clamp(0.4 * normal.x + 0.25 * normal.y + 0.9 * normal.z, 0, 1);
          const shade = limbShade * lightShade;

          let red = 158;
          let green = 160;
          let blue = 158;
          if (textureAvailable) {
            const u = (normalizeLon180(lon) + 180) / 360;
            const v = clamp((90 - lat) / 180, 0, 1);
            const tx = Math.max(0, Math.min(moonTextureWidth - 1, Math.floor(u * (moonTextureWidth - 1))));
            const ty = Math.max(0, Math.min(moonTextureHeight - 1, Math.floor(v * (moonTextureHeight - 1))));
            const textureIndex = (ty * moonTextureWidth + tx) * 4;
            red = moonTextureData[textureIndex];
            green = moonTextureData[textureIndex + 1];
            blue = moonTextureData[textureIndex + 2];
          }

          output[outIndex] = Math.round(red * shade);
          output[outIndex + 1] = Math.round(green * shade);
          output[outIndex + 2] = Math.round(blue * shade);
          output[outIndex + 3] = 255;
        }
      }

      sphereContext.putImageData(image, 0, 0);
      moonSphereCache = { key, canvas: sphereCanvas };
      return sphereCanvas;
    }

    function moonLabelLayout(radius) {
      const minDiameter = moonLabelMinDiameter(radius);
      const maxLabels = radius < 80 ? 18 : radius < 150 ? 42 : radius < 300 ? 90 : radius < 650 ? 140 : 220;
      const textLabelLimit = isInteracting ? Math.min(maxLabels, 48) : maxLabels;
      const key = `${radius.toFixed(2)}|${camera.yaw}|${camera.pitch}|${camera.roll}|${minDiameter}|${textLabelLimit}|${moonLabelRecords.length}`;
      if (moonLabelLayoutCache.key === key) return moonLabelLayoutCache;

      const inspectionLimit = maxLabels * 8;
      const candidates = [];
      let inspected = 0;
      for (const record of moonLabelRecords) {
        if (record.diameterKm < minDiameter || inspected >= inspectionLimit) break;
        inspected += 1;
        const rotated = rotateRelative(record.normal);
        if (rotated.z <= 0) continue;
        candidates.push({
          name: record.name,
          xOffset: rotated.x * radius,
          yOffset: -rotated.y * radius,
          visibility: rotated.z,
        });
      }
      moonLabelLayoutCache = { key, candidates, maxLabels, textLabelLimit };
      return moonLabelLayoutCache;
    }

    function drawSelectedMoonFeature(point) {
      if (!selectedMoonFeature || selectedId !== "moon" || point.object.object_id !== "moon") return;
      const surface = moonSurfacePoint(
        point,
        selectedMoonFeature.lat,
        selectedMoonFeature.lon,
      );
      if (!surface) return;

      ctx.save();
      ctx.globalAlpha = 1;
      ctx.strokeStyle = "#f6d36f";
      ctx.fillStyle = "#fff3bd";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(surface.x, surface.y, 8, 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(surface.x - 12, surface.y);
      ctx.lineTo(surface.x + 12, surface.y);
      ctx.moveTo(surface.x, surface.y - 12);
      ctx.lineTo(surface.x, surface.y + 12);
      ctx.stroke();
      ctx.font = "bold 14px Times New Roman";
      ctx.textAlign = "left";
      ctx.textBaseline = "bottom";
      ctx.lineWidth = 4;
      ctx.strokeStyle = "rgba(0,0,0,0.9)";
      ctx.strokeText(selectedMoonFeature.name, surface.x + 14, surface.y - 10);
      ctx.fillStyle = "#fff3bd";
      ctx.fillText(selectedMoonFeature.name, surface.x + 14, surface.y - 10);
      ctx.restore();
    }

    function prioritizeSelectedPin() {
      const index = personalPinCache.findIndex(entry => entry.record.id === selectedSurfacePin?.id);
      if (index > 0) personalPinCache.unshift(personalPinCache.splice(index,1)[0]);
    }

    function drawPersonalPins(point) {
      if (selectedId !== "moon" || point.object.object_id !== "moon" || point.visualRadius < 36 || !savedPlaces?.showPins) return;
      ctx.save();
      ctx.globalAlpha = 1;
      ctx.font = "14px Times New Roman";
      ctx.textBaseline = "bottom";
      const visible = [];
      // Normals are cached on storage changes, not rebuilt from IndexedDB during camera movement.
      for (const entry of personalPinCache) {
        const normal = rotateRelative(entry.normal);
        if (normal.z <= 0) continue;
        const x = point.x + normal.x * point.visualRadius, y = point.y - normal.y * point.visualRadius;
        if (x < -8 || y < -8 || x > canvas.clientWidth + 8 || y > canvas.clientHeight + 8) continue;
        visible.push({entry,x,y});
        if (visible.length >= 200) break;
      }
      // The selected pin is first in the budget, but drawn/hit-tested last so it wins overlaps.
      for (let index = visible.length - 1; index >= 0; index--) {
        const {entry,x,y} = visible[index];
        const active = selectedSurfacePin?.id === entry.record.id;
        const size = active ? 8 : 6;
        ctx.beginPath();
        ctx.moveTo(x,y-size); ctx.lineTo(x+size,y); ctx.lineTo(x,y+size); ctx.lineTo(x-size,y); ctx.closePath();
        ctx.fillStyle = "#7ce8dc"; ctx.fill();
        ctx.strokeStyle = "#061a20"; ctx.lineWidth = 2; ctx.stroke();
        const label = t("Pin: {name}",{name:entry.record.name});
        let labelRect = null;
        if (index < 25 || active) {
          const labelX = x + 11, labelY = y - 6;
          ctx.strokeStyle = "#000"; ctx.lineWidth = 3; ctx.strokeText(label,labelX,labelY);
          ctx.fillStyle = "#aafff4"; ctx.fillText(label,labelX,labelY);
          labelRect = {left:labelX, right:labelX+ctx.measureText(label).width, top:labelY-16, bottom:labelY+2};
        }
        plottedPersonalPins.push({record:entry.record,x,y,labelRect});
      }
      ctx.restore();
    }

    function hitTestPersonalPin(x,y) {
      return [...plottedPersonalPins].reverse().find(pin => Math.hypot(pin.x-x,pin.y-y) <= 11
        || (pin.labelRect && x >= pin.labelRect.left && x <= pin.labelRect.right && y >= pin.labelRect.top && y <= pin.labelRect.bottom));
    }

    function drawMoonFeatureLabels(point) {
      if (!showMoonLabels || point.object.object_id !== "moon" || point.object.object_id !== selectedId) return;
      if (!moonLabelRecords.length || point.visualRadius < 36) return;
      const layout = moonLabelLayout(point.visualRadius);
      let featuresDrawn = 0;

      ctx.save();
      ctx.font = point.visualRadius > 130 ? "12px Times New Roman" : "10px Times New Roman";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      for (const candidate of layout.candidates) {
        if (featuresDrawn >= layout.maxLabels) break;
        const x = point.x + candidate.xOffset;
        const y = point.y + candidate.yOffset;
        if (x < -100 || x > canvas.clientWidth + 100 || y < -30 || y > canvas.clientHeight + 30) continue;
        ctx.globalAlpha = Math.max(0.35, Math.min(1, candidate.visibility));
        if (isInteracting) {
          ctx.fillStyle = "rgba(245,248,255,0.82)";
          ctx.beginPath();
          ctx.arc(x, y, 1.5, 0, Math.PI * 2);
          ctx.fill();
        }
        if (featuresDrawn < layout.textLabelLimit) {
          ctx.strokeStyle = "rgba(0,0,0,0.82)";
          ctx.lineWidth = 3;
          ctx.strokeText(candidate.name, x, y);
          ctx.fillStyle = "rgba(245,248,255,0.92)";
          ctx.fillText(candidate.name, x, y);
        }
        featuresDrawn += 1;
      }
      ctx.restore();
    }
    function moonLabelMinDiameter(radiusPx) {
      if (radiusPx < 50) return 900;
      if (radiusPx < 100) return 350;
      if (radiusPx < 200) return 110;
      if (radiusPx < 420) return 35;
      if (radiusPx < 800) return 12;
      return 0;
    }

    function isPriorityMoonFeature(feature) {
      const props = feature.properties || {};
      const type = String(props.type || "").toLowerCase();
      const name = String(props.name || "").toLowerCase();
      return /mare|maria|oceanus|sinus|lacus|palus|planitia|basin|crater|mons|montes|vallis|valles|catena|rima/.test(type)
        || /apollo|tranquillitatis|imbrium|orientale|tycho|copernicus|kepler/.test(name);
    }


    function satelliteCategoryColor(category) {
      return SATELLITE_CATEGORY_COLORS[category] || "#62f2ff";
    }

    function satelliteDisplayName(satellite) {
      if (!showSatelliteFlags || !satellite.owner_flag_emoji) return satellite.name;
      return `${satellite.name} ${satellite.owner_flag_emoji}`;
    }

    function satelliteLabelWidth(satellite, selected, displayName) {
      const key = `${satellite.object_id}|${selected}|${showSatelliteFlags}`;
      const cached = satelliteLabelWidthCache.get(key);
      if (cached !== undefined) return cached;
      const width = ctx.measureText(displayName).width;
      satelliteLabelWidthCache.set(key, width);
      return width;
    }

    function drawSatelliteTracks(projection) {
      if (!showSatellites || !showSatelliteTracks || satelliteTrackWorldCache.length === 0) return;
      if (!satelliteLayerMayBeVisible(projection)) return;
      const sampleStep = trajectorySampleStep();
      const categoryBatches = new Map();
      for (const entry of satelliteTrackWorldCache) {
        if (entry.points.length < 2) continue;
        const category = entry.track.category || "stations";
        if (!categoryBatches.has(category)) categoryBatches.set(category, []);
        categoryBatches.get(category).push(entry.points);
      }

      ctx.save();
      ctx.globalAlpha = isInteracting ? 0.16 : 0.22;
      ctx.lineWidth = 1;
      ctx.setLineDash([]);
      for (const [category, tracks] of categoryBatches.entries()) {
        ctx.strokeStyle = satelliteCategoryColor(category);
        ctx.beginPath();
        for (const points of tracks) {
          let lastIndex = 0;
          for (let index = 0; index < points.length; index += sampleStep) {
            const projected = projectWorld(points[index], projection);
            if (index === 0) ctx.moveTo(projected.x, projected.y);
            else ctx.lineTo(projected.x, projected.y);
            lastIndex = index;
          }
          if (lastIndex !== points.length - 1) {
            const projected = projectWorld(points[points.length - 1], projection);
            ctx.lineTo(projected.x, projected.y);
          }
        }
        ctx.stroke();
      }
      ctx.restore();
    }
    function drawSatellites(projection) {
      satellitePlotted = [];
      if (!showSatellites || !satelliteLayerMayBeVisible(projection)) return;
      for (const entry of satelliteWorlds()) {
        const projected = projectWorld(entry.world, projection);
        if (
          projected.x < -24
          || projected.x > canvas.clientWidth + 24
          || projected.y < -24
          || projected.y > canvas.clientHeight + 24
        ) continue;
        const selected = entry.satellite.object_id === selectedId;
        const radius = selected ? 5.2 : 3.2;
        const color = satelliteCategoryColor(entry.satellite.category);
        let labelRect = null;
        ctx.save();
        ctx.fillStyle = color;
        ctx.shadowColor = color;
        ctx.shadowBlur = isInteracting ? 0 : selected ? 14 : 8;
        ctx.beginPath();
        ctx.arc(projected.x, projected.y, radius, 0, Math.PI * 2);
        ctx.fill();
        if (selected) {
          ctx.shadowBlur = 0;
          ctx.strokeStyle = "#ffffff";
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.arc(projected.x, projected.y, radius + 5, 0, Math.PI * 2);
          ctx.stroke();
        }
        if (camera.zoom >= 1400 || selected) {
          ctx.shadowBlur = 0;
          ctx.fillStyle = selected ? "#ffffff" : "rgba(235,244,255,0.84)";
          ctx.font = selected ? "bold 12px Times New Roman" : "12px Times New Roman";
          const labelX = projected.x + 8;
          const labelY = projected.y - 7;
          const displayName = satelliteDisplayName(entry.satellite);
          const labelWidth = satelliteLabelWidth(entry.satellite, selected, displayName);
          ctx.fillText(displayName, labelX, labelY);
          labelRect = { left: labelX - 3, right: labelX + labelWidth + 5, top: labelY - 14, bottom: labelY + 4 };
        }
        ctx.restore();
        satellitePlotted.push({
          satellite: entry.satellite,
          world: entry.world,
          projected,
          x: projected.x,
          y: projected.y,
          radius,
          labelRect,
        });
      }
    }

    function velocityArrowGeometry(point) {
      const motion = motionMetrics(point.object);
      const offset = Math.min(point.visualRadius, 72) + 12;
      if (!motion) {
        const hasVelocityVector = Boolean(point.object.state_vector.velocity_km_s);
        return {
          kind: hasVelocityVector ? "stationary" : "unavailable",
          x: point.x + offset,
          y: point.y,
          motion: null,
        };
      }
      const rotated = rotateRelative(motion.unit);
      const screenLength = Math.hypot(rotated.x, rotated.y);

      if (screenLength < 0.035) {
        return {
          kind: "depth",
          x: point.x,
          y: point.y - offset,
          towardViewer: rotated.z >= 0,
          motion,
        };
      }

      const directionX = rotated.x / screenLength;
      const directionY = -rotated.y / screenLength;
      const startX = point.x + directionX * offset;
      const startY = point.y + directionY * offset;
      const tipX = startX + directionX * 28;
      const tipY = startY + directionY * 28;
      return { kind: "arrow", startX, startY, tipX, tipY, directionX, directionY, motion };
    }

    function drawVelocityArrow(point) {
      point.velocityArrow = null;
      if (!showVelocityArrows) return;
      const geometry = velocityArrowGeometry(point);
      if (!geometry) return;
      point.velocityArrow = geometry;

      ctx.save();
      ctx.strokeStyle = point.object.object_id === selectedId ? "#fff2c2" : "#d8b96e";
      ctx.fillStyle = ctx.strokeStyle;
      ctx.lineWidth = point.object.object_id === selectedId ? 2 : 1.4;
      ctx.globalAlpha = point.projected.depth < -0.05 ? 0.56 : 0.94;

      if (geometry.kind === "stationary" || geometry.kind === "unavailable") {
        ctx.font = "12px Times New Roman";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(geometry.kind === "stationary" ? "v=0" : "v?", geometry.x, geometry.y);
      } else if (geometry.kind === "depth") {
        ctx.beginPath();
        ctx.arc(geometry.x, geometry.y, 6, 0, Math.PI * 2);
        ctx.stroke();
        if (geometry.towardViewer) {
          ctx.beginPath();
          ctx.arc(geometry.x, geometry.y, 1.8, 0, Math.PI * 2);
          ctx.fill();
        } else {
          ctx.beginPath();
          ctx.moveTo(geometry.x - 3.5, geometry.y - 3.5);
          ctx.lineTo(geometry.x + 3.5, geometry.y + 3.5);
          ctx.moveTo(geometry.x + 3.5, geometry.y - 3.5);
          ctx.lineTo(geometry.x - 3.5, geometry.y + 3.5);
          ctx.stroke();
        }
      } else {
        ctx.beginPath();
        ctx.moveTo(geometry.startX, geometry.startY);
        ctx.lineTo(geometry.tipX, geometry.tipY);
        ctx.stroke();
        const headLength = 7;
        const headWidth = 4.5;
        const baseX = geometry.tipX - geometry.directionX * headLength;
        const baseY = geometry.tipY - geometry.directionY * headLength;
        const perpendicularX = -geometry.directionY;
        const perpendicularY = geometry.directionX;
        ctx.beginPath();
        ctx.moveTo(geometry.tipX, geometry.tipY);
        ctx.lineTo(baseX + perpendicularX * headWidth, baseY + perpendicularY * headWidth);
        ctx.lineTo(baseX - perpendicularX * headWidth, baseY - perpendicularY * headWidth);
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();
    }

    function drawNorthMarker(point) {
      if (!showNorthMarkers || point.object.object_id !== "moon") return;
      const north = rotateRelative({ x: 0, y: 0, z: 1 });
      const screenLength = Math.hypot(north.x, north.y);
      const offset = Math.min(point.visualRadius, 72) + 15;
      const directionX = screenLength < 0.035 ? 0 : north.x / screenLength;
      const directionY = screenLength < 0.035 ? -1 : -north.y / screenLength;
      const x = point.x + directionX * offset;
      const y = point.y + directionY * offset;

      ctx.save();
      ctx.font = point.object.object_id === selectedId ? "bold 14px Times New Roman" : "14px Times New Roman";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.lineWidth = 3;
      ctx.strokeStyle = "rgba(0,0,0,0.86)";
      ctx.strokeText("N", x, y);
      ctx.fillStyle = "#b9c8e6";
      ctx.fillText("N", x, y);
      if (screenLength < 0.035) {
        ctx.fillStyle = north.z >= 0 ? "#b9c8e6" : "rgba(185,200,230,0.55)";
        ctx.beginPath();
        ctx.arc(x + 8, y, 1.7, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    function distanceToSegment(x, y, x1, y1, x2, y2) {
      const dx = x2 - x1;
      const dy = y2 - y1;
      const lengthSquared = dx * dx + dy * dy;
      if (lengthSquared === 0) return Math.hypot(x - x1, y - y1);
      const t = clamp(((x - x1) * dx + (y - y1) * dy) / lengthSquared, 0, 1);
      return Math.hypot(x - (x1 + t * dx), y - (y1 + t * dy));
    }

    function hitTestVelocityArrow(x, y) {
      if (!showVelocityArrows) return null;
      return [...plotted].reverse().find((point) => {
        const arrow = point.velocityArrow;
        if (!arrow) return false;
        if (arrow.kind !== "arrow") return Math.hypot(x - arrow.x, y - arrow.y) <= 11;
        return distanceToSegment(x, y, arrow.startX, arrow.startY, arrow.tipX, arrow.tipY) <= 8;
      }) || null;
    }

    function draw() {
      plottedPersonalPins = [];
      const projection = getProjection();
      const { width, height } = projection;
      ctx = sceneContext;
      moonWebGlRenderer?.clear();
      sceneContext.clearRect(0, 0, width, height);
      annotationContext.clearRect(0, 0, width, height);

      const lunarInspectionMode = selectedId === "moon" && camera.zoom >= 2000;
      if (!lunarInspectionMode) {
        drawLightYearGrid(projection);
        drawLightYearShells(projection);
        drawAsteroidBelt(projection);
        drawDistanceGuides(projection);
        drawOrbitTrails(projection);
        drawEarthMoonLink(projection);
        drawNaturalSatelliteLinks(projection);
        drawSatelliteTracks(projection);
        drawSatellites(projection);
      }

      plotted = projection.worldEntries.map(({ object, world }) => {
        const projected = projectWorld(world, projection);
        const radius = object.object_type === "star" ? 13 : object.object_id === selectedId ? 8 : 6;
        return { object, projected, x: projected.x, y: projected.y, radius, visualRadius: radius, drawPriority: drawPriority(object) };
      }).sort((left, right) => left.drawPriority - right.drawPriority || left.projected.depth - right.projected.depth);

      for (const point of plotted) {
        point.visualRadius = bodyVisualRadius(point);
        const visibilityMargin = point.visualRadius + 180;
        point.isVisible = !(
          point.x < -visibilityMargin
          || point.x > width + visibilityMargin
          || point.y < -visibilityMargin
          || point.y > height + visibilityMargin
        );
        if (!point.isVisible) continue;
        ctx.save();
        ctx.globalAlpha = point.projected.depth < -0.05 ? 0.58 : 1;
        point.usesMoonLayer = false;
        if (point.object.object_id === "moon" && point.visualRadius > 12) {
          point.usesMoonLayer = drawMoonSurface(point, point.visualRadius);
        } else {
          ctx.shadowColor = point.object.display_color_hex;
          ctx.shadowBlur = point.object.object_type === "star" ? 28 : 10;
          ctx.fillStyle = point.object.display_color_hex;
          ctx.beginPath();
          ctx.arc(point.x, point.y, point.radius, 0, Math.PI * 2);
          ctx.fill();
          if (point.object.object_id === selectedId) {
            ctx.strokeStyle = "#ffffff";
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.arc(point.x, point.y, point.radius + 6, 0, Math.PI * 2);
            ctx.stroke();
          }
        }
        ctx.shadowBlur = 0;
        ctx.fillStyle = "#edf3ff";
        ctx.font = point.object.object_id === selectedId ? "bold 14px Times New Roman" : "14px Times New Roman";
        const labelX = point.x + point.visualRadius + 8;
        const labelY = point.y - point.visualRadius - 6;
        const labelWidth = ctx.measureText(bodyName(point.object.object_id, point.object.name)).width;
        ctx.fillText(bodyName(point.object.object_id, point.object.name), labelX, labelY);
        point.labelRect = { left: labelX - 2, right: labelX + labelWidth + 4, top: labelY - 15, bottom: labelY + 4 };
        ctx.restore();
      }

      for (const point of plotted) {
        if (!point.isVisible || point.usesMoonLayer) continue;
        drawNorthMarker(point);
        drawVelocityArrow(point);
      }

      for (const point of plotted) {
        if (point.isVisible && !point.usesMoonLayer) {
          drawMoonFeatureLabels(point);
          drawSelectedMoonFeature(point);
          drawPersonalPins(point);
        }
      }

      // WebGL sits between the scientific scene and this transparent annotation layer.
      ctx = annotationContext;
      for (const point of plotted) {
        if (!point.isVisible || !point.usesMoonLayer) continue;
        ctx.globalAlpha = point.projected.depth < -0.05 ? 0.58 : 1;
        drawMoonOutline(point, point.visualRadius);
        drawNorthMarker(point);
        drawVelocityArrow(point);
        drawMoonFeatureLabels(point);
        drawSelectedMoonFeature(point);
        drawPersonalPins(point);
        ctx.globalAlpha = 1;
      }
      ctx = sceneContext;
    }

    function rebuildUniversalSearchCandidates() {
      const objectCandidates = snapshotObjects.map((object) => ({
        kind: "object",
        kindPriority: 0,
        secondarySort: object.sort_order ?? 0,
        id: object.object_id,
        name: bodyName(object.object_id, object.name),
        meta: `${object.object_type.replaceAll("_", " ")} | ${objectFolderName(object)}`,
        searchText: `${bodySearchNames(object.object_id, object.name)} ${object.object_id} ${object.object_type} ${objectFolderName(object)} ${objectSystemRoot(object)}`,
      }));
      const lunarCandidates = moonSearchRecords.map((feature) => ({
        kind: "lunar-feature",
        kindPriority: 1,
        secondarySort: -feature.diameterKm,
        id: feature.id,
        name: feature.name,
        meta: `Moon | ${feature.type} | ${feature.diameterKm.toLocaleString(undefined, { maximumFractionDigits: 2 })} km`,
        searchText: feature.searchText,
        feature,
      }));
      const satelliteCandidates = satellites.map((satellite) => ({
        kind: "satellite",
        kindPriority: 2,
        secondarySort: Number(satellite.object_id.replace(/^sat-/, "")) || 0,
        id: satellite.object_id,
        name: satellite.name,
        meta: `Artificial Earth satellite | ${SATELLITE_CATEGORY_LABELS[satellite.category] || satellite.category || "CelesTrak"}`,
        searchText: `${satellite.name} ${satellite.object_id} ${satellite.category || ""} ${satellite.owner_name || ""} artificial Earth satellite`,
      }));
      universalSearchCandidates = [
        ...workspaceRecords.map(record => ({
          kind:"saved-place",kindPriority:0,id:record.id,name:record.name,record,
          meta:record.kind === "surface_annotation" ? "Private pin | " + record.body_id : "Private bookmark",
          searchText:[record.name,record.notes,...record.tags,"private saved pin bookmark"].join(" "),
        })),
        ...objectCandidates,
        ...lunarCandidates,
        ...satelliteCandidates,
      ].map((candidate) => ({
        ...candidate,
        normalizedName: normalizeSearchText(candidate.name),
        normalizedSearchText: normalizeSearchText(candidate.searchText || candidate.name),
      }));
    }

    function searchResultKindLabel(kind) {
      if (kind === "saved-place") return t("Saved place");
      if (kind === "lunar-feature") return t("Lunar feature");
      if (kind === "satellite") return t("Satellite");
      return t("Body");
    }

    function updateSearchStatus() {
      const parts = [
        t("{count} catalog bodies", {count:snapshotObjects.length}),
        moonLabelsLoading
          ? t("loading lunar names")
          : moonLabelsFailed
            ? t("lunar names unavailable")
            : t("{count} adopted IAU lunar features", {count:moonSearchRecords.length.toLocaleString()}),
      ];
      if (!satelliteOverlayAllowed()) {
        parts.push(t("find artificial objects in the public catalog"));
      } else if (satelliteSearchLoading) {
        parts.push(t("loading artificial satellites"));
      } else if (satellites.length) {
        parts.push(t("{count} artificial satellites", {count:satellites.length}));
      } else if (satelliteSearchAttempted) {
        parts.push(t("artificial satellites unavailable"));
      } else if (pilot.desktop_mode) {
        parts.push(t("Enable the satellite layer to load public objects."));
      } else {
        parts.push(t("artificial satellites load on first search"));
      }
      universalSearchStatus.textContent = parts.join(" | ") + ".";
    }

    function closeUniversalSearch() {
      universalSearchResults.hidden = true;
      universalSearchResults.innerHTML = "";
      objectSearchInput.setAttribute("aria-expanded", "false");
      objectSearchInput.removeAttribute("aria-activedescendant");
      visibleSearchResults = [];
      activeSearchResultIndex = -1;
    }

    function setActiveSearchResult(index) {
      if (!visibleSearchResults.length) return;
      activeSearchResultIndex = (index + visibleSearchResults.length) % visibleSearchResults.length;
      const buttons = [...universalSearchResults.querySelectorAll(".search-result")];
      buttons.forEach((button, buttonIndex) => {
        const active = buttonIndex === activeSearchResultIndex;
        button.classList.toggle("active", active);
        button.setAttribute("aria-selected", String(active));
      });
      const activeButton = buttons[activeSearchResultIndex];
      if (activeButton) {
        objectSearchInput.setAttribute("aria-activedescendant", activeButton.id);
        activeButton.scrollIntoView({ block: "nearest" });
      }
    }

    function renderUniversalSearchResults() {
      updateSearchStatus();
      const query = objectSearchInput.value.trim();
      if (!query) {
        closeUniversalSearch();
        return;
      }

      visibleSearchResults = searchCandidates(universalSearchCandidates, query, 14);
      universalSearchResults.innerHTML = "";
      universalSearchResults.hidden = false;
      objectSearchInput.setAttribute("aria-expanded", "true");

      if (!visibleSearchResults.length) {
        const message = document.createElement("div");
        message.className = "search-message";
        uiText(message, moonLabelsLoading
          ? "No current match. Official lunar names are still loading."
          : "No matching body, satellite, or adopted lunar feature.");
        universalSearchResults.appendChild(message);
        activeSearchResultIndex = -1;
        objectSearchInput.removeAttribute("aria-activedescendant");
        return;
      }

      visibleSearchResults.forEach((result, index) => {
        const button = document.createElement("button");
        button.type = "button";
        button.id = `universal-search-result-${index}`;
        button.className = "search-result";
        button.setAttribute("role", "option");
        button.setAttribute("aria-selected", "false");
        button.innerHTML = `<span class="search-result-name">${escapeHtml(result.name)}</span><span class="search-result-kind">${searchResultKindLabel(result.kind)}</span><span class="search-result-meta">${escapeHtml(result.meta)}</span>`;
        button.addEventListener("mouseenter", () => setActiveSearchResult(index));
        button.addEventListener("click", () => chooseSearchResult(result));
        universalSearchResults.appendChild(button);
      });
      setActiveSearchResult(0);
    }

    async function ensureSatellitesForSearch() {
      if (!satelliteOverlayAllowed() || (pilot.desktop_mode && !showSatellites)) return;
      if (satellites.length || satelliteSearchAttempted || satelliteSearchLoading) return;
      satelliteSearchAttempted = true;
      satelliteSearchLoading = true;
      updateSearchStatus();
      await loadSatellites();
      satelliteSearchLoading = false;
      rebuildUniversalSearchCandidates();
      renderUniversalSearchResults();
    }

    function chooseSearchResult(result) {
      objectSearchInput.value = result.name;
      closeUniversalSearch();
      if (result.kind === "saved-place") {
        objectFilter = ""; renderList();
        void savedPlaces.navigateRecord(result.record);
        return;
      }
      if (result.kind === "lunar-feature") {
        objectFilter = "";
        renderList();
        navigateToMoonFeature(result.feature);
        return;
      }
      if (result.kind === "satellite") {
        objectFilter = "";
        renderList();
        showSatellites = true;
        showSatellitesInput.checked = true;
        navigateToObjectFromSearch(result.id);
        return;
      }
      objectFilter = normalizeSearchText(result.name);
      renderList();
      navigateToObjectFromSearch(result.id);
    }

    function objectMatchesFilter(object) {
      if (!objectFilter) return true;
      const haystack = normalizeSearchText(`${bodySearchNames(object.object_id, object.name)} ${object.object_id} ${object.object_type} ${object.source.badge_label} ${objectFolderName(object)} ${objectSystemRoot(object)}`);
      return haystack.includes(objectFilter);
    }

    function createObjectRow(object) {
      const row = document.createElement("button");
      row.type = "button";
      row.className = `object-row ${object.object_id === selectedId ? "selected" : ""}`;
      row.draggable = sortMode === "custom";
      const timeLabel = isFixedReference(object) ? escapeHtml(object.data_quality.label) : object.time_mode === "simulation"
        ? "clock model"
        : object.time_mode === "parent-relative-snapshot"
          ? "cached offset"
          : "cached snapshot";
      row.innerHTML = `<span class="swatch" style="background:${escapeHtml(object.display_color_hex)}"></span><span class="object-main"><strong>${escapeHtml(bodyName(object.object_id, object.name))}</strong><span class="object-id" data-i18n="">object_id: <code>${escapeHtml(object.object_id)}</code></span><span class="mini-line">${escapeHtml(object.object_type)} | ${escapeHtml(object.data_quality.label)} | ${timeLabel}</span></span><span class="focus-button" data-i18n="">Zoom</span>`;
      row.addEventListener("click", (event) => {
        if (event.target.closest(".focus-button")) {
          focusObject(object.object_id);
          return;
        }
        select(object.object_id, { preserveScreen: true });
      });
      row.addEventListener("dblclick", () => focusObject(object.object_id));
      row.addEventListener("dragstart", (event) => {
        if (sortMode !== "custom") return;
        event.dataTransfer.setData("text/plain", object.object_id);
        event.dataTransfer.effectAllowed = "move";
      });
      row.addEventListener("dragover", (event) => {
        if (sortMode !== "custom") return;
        event.preventDefault();
        row.classList.add("drag-over");
      });
      row.addEventListener("dragleave", () => row.classList.remove("drag-over"));
      row.addEventListener("drop", (event) => {
        if (sortMode !== "custom") return;
        event.preventDefault();
        row.classList.remove("drag-over");
        moveCustomObject(event.dataTransfer.getData("text/plain"), object.object_id);
      });
      return row;
    }

    function createFolderSection(folderName, folderObjects) {
      const folder = document.createElement("section");
      folder.className = "object-folder";
      const heading = document.createElement("div");
      heading.className = "object-folder-title";
      uiText(heading, `${folderName} (${folderObjects.length})`);
      folder.appendChild(heading);
      for (const object of folderObjects) {
        folder.appendChild(createObjectRow(object));
      }
      return folder;
    }

    function renderList() {
      list.innerHTML = "";
      const visible = orderedObjects().filter(objectMatchesFilter);
      if (visible.length === 0) {
        list.innerHTML = '<p class="empty" data-i18n="">No objects match the current search.</p>';
        return;
      }

      const rootGroups = new Map();
      for (const object of visible) {
        const rootName = objectSystemRoot(object);
        const folderName = objectFolderName(object);
        if (!rootGroups.has(rootName)) rootGroups.set(rootName, new Map());
        const folders = rootGroups.get(rootName);
        if (!folders.has(folderName)) folders.set(folderName, []);
        folders.get(folderName).push(object);
      }

      [...rootGroups.entries()]
        .sort(([left], [right]) => (left === "Solar System" ? -1 : right === "Solar System" ? 1 : left.localeCompare(right)))
        .forEach(([rootName, folders]) => {
          const root = document.createElement("details");
          root.className = "object-system-root";
          root.open = true;
          const rootSummary = document.createElement("summary");
          const objectCount = [...folders.values()].reduce((total, entries) => total + entries.length, 0);
          uiText(rootSummary, `${rootName} (${objectCount})`);
          root.appendChild(rootSummary);

          [...folders.entries()]
            .sort(([left], [right]) => folderSortIndex(left) - folderSortIndex(right) || left.localeCompare(right))
            .forEach(([folderName, folderObjects]) => {
              if (isNestedSystemFolder(folderName)) {
                const node = document.createElement("details");
                node.className = "object-system-node";
                node.open = true;
                const summary = document.createElement("summary");
                const systemLabel = systemLabelFromFolder(folderName);
                uiText(summary, systemLabel);
                node.appendChild(summary);
                node.appendChild(createFolderSection(`${systemLabel} System`, folderObjects));
                root.appendChild(node);
              } else {
                root.appendChild(createFolderSection(folderName, folderObjects));
              }
            });

          list.appendChild(root);
        });
    }

    function renderMotionDetails(object) {
      if (motionDetailsId !== object.object_id) return "";
      const motion = motionMetrics(object);
      if (!motion) {
        const message = object.state_vector.velocity_km_s
          ? "The velocity magnitude is zero in this reference frame, so there is no trajectory direction to draw."
          : "No velocity vector is available for this object, so a trajectory direction cannot be derived.";
        return `<section class="motion-details"><h3 data-i18n="">Motion at epoch</h3><span class="badge">${escapeHtml(object.source.badge_label)}</span><p class="motion-note">${message}</p></section>`;
      }

      const radial = motion.radialSpeedKmS === null
        ? "not available"
        : `${motion.radialSpeedKmS.toFixed(6)} km/s (${motion.radialSpeedKmS >= 0 ? "away from" : "toward"} the Sun)`;
      const tangential = motion.tangentialSpeedKmS === null ? "not available" : `${motion.tangentialSpeedKmS.toFixed(6)} km/s`;
      return `<section class="motion-details">
        <h3 data-i18n="">Motion at state-vector epoch</h3>
        <span class="badge">${escapeHtml(object.source.badge_label)}</span>
        <dl>
          <div><dt data-i18n="">Speed magnitude</dt><dd data-i18n="">${motion.speedKmS.toFixed(6)} km/s</dd></div>
          <div><dt data-i18n="">Direction unit vector</dt><dd>(${motion.unit.x.toFixed(6)}, ${motion.unit.y.toFixed(6)}, ${motion.unit.z.toFixed(6)})</dd></div>
          <div><dt data-i18n="">Velocity direction</dt><dd>Ecliptic longitude ${motion.longitudeDeg.toFixed(3)} deg; latitude ${motion.latitudeDeg.toFixed(3)} deg</dd></div>
          <div><dt data-i18n="">Heliocentric radial component</dt><dd>${radial}</dd></div>
          <div><dt data-i18n="">Heliocentric tangential component</dt><dd>${tangential}</dd></div>
          <div><dt data-i18n="">Vector epoch</dt><dd>${escapeHtml(object.state_vector.epoch_utc)}</dd></div>
          <div><dt data-i18n="">Reference frame</dt><dd>${escapeHtml(object.state_vector.reference_frame)}</dd></div>
          <div><dt data-i18n="">Source</dt><dd>${escapeHtml(object.source.provider)}</dd></div>
        </dl>
        <p class="motion-note">The arrow is the velocity vector projected into the current camera view. A circled dot means motion nearly toward the camera; a circled cross means nearly away. It is instantaneous direction at the listed epoch, not a prediction of the complete orbit.</p>
      </section>`;
    }

    function formatEvidenceStatus(value) {
      return String(value || "unknown").replaceAll("_", " ");
    }

    function renderCompositionDetails(object) {
      const composition = object.composition;
      if (!composition) {
        return '<section class="motion-details"><h3 data-i18n="">Composition and water/ice</h3><p class="motion-note" data-i18n="">No curated composition profile is available.</p></section>';
      }
      const components = (composition.principal_components || [])
        .map((component) => escapeHtml(component))
        .join("; ");
      return `<section class="motion-details">
        <h3 data-i18n="">Composition and water/ice</h3>
        <span class="badge" data-i18n="">Composition: ${escapeHtml(formatEvidenceStatus(composition.confidence))}</span>
        <dl>
          <div><dt data-i18n="">Summary</dt><dd>${escapeHtml(composition.summary)}</dd></div>
          <div><dt data-i18n="">Principal components</dt><dd>${components || "unknown"}</dd></div>
          <div><dt data-i18n="">Water / ice status</dt><dd>${escapeHtml(formatEvidenceStatus(composition.water_ice_status))}</dd></div>
          <div><dt data-i18n="">Water / ice evidence</dt><dd>${escapeHtml(composition.water_ice_summary)}</dd></div>
          <div><dt data-i18n="">Evidence caveat</dt><dd>${escapeHtml(composition.evidence_note)}</dd></div>
          <div><dt data-i18n="">Composition source</dt><dd><a href="${escapeHtml(composition.source_url)}" target="_blank" rel="noreferrer">${escapeHtml(composition.source_name)}</a></dd></div>
        </dl>
      </section>`;
    }

    function renderSatelliteDetails(satellite) {
      const position = satellite.position_km;
      const velocityVector = satellite.velocity_km_s;
      const distanceFromEarthCenterKm = Math.hypot(position.x_km, position.y_km, position.z_km);
      const approximateAltitudeKm = Math.max(0, distanceFromEarthCenterKm - WGS72_EARTH_RADIUS_KM);
      const speedKmS = velocityVector
        ? Math.hypot(velocityVector.x_km_s, velocityVector.y_km_s, velocityVector.z_km_s)
        : null;
      const track = satelliteTracks.find((entry) => entry.object_id === satellite.object_id);
      const category = SATELLITE_CATEGORY_LABELS[satellite.category] || satellite.category || "Uncategorized CelesTrak object";
      const color = satelliteCategoryColor(satellite.category);
      const noradId = satellite.object_id.replace(/^sat-/, "");
      const ownerKind = SATELLITE_OWNER_KIND_LABELS[satellite.owner_kind] || "not available";
      const ownerFlag = satellite.owner_flag_emoji ? `${escapeHtml(satellite.owner_flag_emoji)} ` : "";
      const ownerCode = satellite.owner_code ? ` (<code>${escapeHtml(satellite.owner_code)}</code>)` : "";
      const ownerDisplay = satellite.owner_name
        ? `${ownerFlag}${escapeHtml(satellite.owner_name)}${ownerCode}`
        : "not available from the current SATCAT response";
      const nationalityDisplay = satellite.owner_flag_emoji
        ? `${escapeHtml(satellite.owner_flag_emoji)} Unicode flag sequence derived from the SATCAT country attribution`
        : satellite.owner_kind === "organization" || satellite.owner_kind === "historical_region"
          ? "No single-country flag assigned; this record is not a single-country attribution."
          : "No country flag available.";
      const ownerSource = satellite.owner_source_url
        ? `<a href="${escapeHtml(satellite.owner_source_url)}" target="_blank" rel="noreferrer" data-i18n="">CelesTrak SATCAT OWNER field</a>`
        : "not available";

      details.className = "";
      details.innerHTML = `<dl>
        <div><dt data-i18n="">Name</dt><dd>${escapeHtml(satellite.name)}</dd></div>
        <div><dt data-i18n="">NORAD catalog ID</dt><dd><code>${escapeHtml(noradId)}</code></dd></div>
        <div><dt data-i18n="">Viewer object_id</dt><dd><code>${escapeHtml(satellite.object_id)}</code></dd></div>
        <div><dt data-i18n="">Type</dt><dd data-i18n="">artificial Earth satellite</dd></div>
        <div><dt data-i18n="">Nationality / owner</dt><dd>${ownerDisplay}</dd></div>
        <div><dt data-i18n="">Ownership classification</dt><dd>${escapeHtml(ownerKind)}</dd></div>
        <div><dt data-i18n="">Nationality flag</dt><dd>${nationalityDisplay}</dd></div>
        <div><dt data-i18n="">Ownership source</dt><dd>${ownerSource}</dd></div>
        <div><dt data-i18n="">CelesTrak group</dt><dd><span style="color:${color}">${escapeHtml(category)}</span></dd></div>
        <div><dt data-i18n="">Color meaning</dt><dd>${color} identifies the CelesTrak group only; it does not indicate owner, operational health, precision, composition, or altitude.</dd></div>
        <div><dt data-i18n="">Quality</dt><dd>${escapeHtml(satellite.data_quality.label)} - ${escapeHtml(satellite.data_quality.tier)}</dd></div>
        <div><dt data-i18n="">Propagation epoch</dt><dd>${escapeHtml(satellite.epoch_utc)}</dd></div>
        <div><dt data-i18n="">Reference frame</dt><dd>${escapeHtml(satellite.reference_frame)}</dd></div>
        <div><dt data-i18n="">Earth-centered position</dt><dd>${vector(position)}</dd></div>
        <div><dt data-i18n="">Earth-centered velocity</dt><dd>${velocity(velocityVector)}</dd></div>
        <div><dt data-i18n="">Speed magnitude</dt><dd>${speedKmS === null ? "not available" : speedKmS.toFixed(6) + " km/s"}</dd></div>
        <div><dt data-i18n="">Distance from Earth center</dt><dd>${km(distanceFromEarthCenterKm)}</dd></div>
        <div><dt data-i18n="">Approx. WGS-72 altitude</dt><dd>${km(approximateAltitudeKm)}</dd></div>
        <div><dt data-i18n="">Approx. orbital period</dt><dd>${track?.orbital_period_minutes ? track.orbital_period_minutes.toFixed(2) + " minutes" : "load orbit tracks to calculate"}</dd></div>
        <div><dt data-i18n="">Source</dt><dd><a href="${escapeHtml(satellite.source.provider_url)}" target="_blank" rel="noreferrer">${escapeHtml(satellite.source.provider)}</a></dd></div>
        ${satellite.tle_line_1 ? `<div><dt data-i18n="">TLE line 1</dt><dd><code>${escapeHtml(satellite.tle_line_1)}</code></dd></div>` : ""}
        ${satellite.tle_line_2 ? `<div><dt data-i18n="">TLE line 2</dt><dd><code>${escapeHtml(satellite.tle_line_2)}</code></dd></div>` : ""}
        ${satellite.source_epoch_utc ? `<div><dt>OMM source epoch (UTC)</dt><dd>${escapeHtml(satellite.source_epoch_utc)}</dd></div><div><dt>Last ingestion (UTC)</dt><dd>${escapeHtml(satellite.last_ingested_at_utc || "unavailable")}</dd></div>` : ""}
      </dl>
      <section class="motion-details">
        <h3 data-i18n="">Precision and interpretation</h3>
        ${diagnosticHtml(satellite.data_quality.summary)}<p class="motion-note" data-i18n="">Altitude subtracts the SGP4 WGS-72 equatorial radius and is only an approximate display value. The orbit track is an Earth-centered TEME SGP4 propagation, not a JPL planetary ephemeris.</p>
      </section>`;
    }

    function renderSelectedSurfacePinDetails() {
      if (!selectedSurfacePin || selectedSurfacePin.body_id !== "moon" || selectedId !== "moon") return "";
      const pin = selectedSurfacePin;
      return `<section class="motion-details">
        <h3 data-i18n="">Private surface pin</h3><span class="badge" style="color:#7ce8dc" data-i18n="">User annotation, not an official feature</span>
        <dl><div><dt data-i18n="">Name</dt><dd>${escapeHtml(pin.name)}</dd></div>
        <div><dt data-i18n="">Latitude</dt><dd data-i18n="">${pin.latitude_deg.toFixed(6)} deg planetocentric</dd></div>
        <div><dt data-i18n="">Longitude</dt><dd data-i18n="">${pin.longitude_deg_east.toFixed(6)} deg east-positive</dd></div>
        <div><dt data-i18n="">Notes</dt><dd style="white-space:pre-wrap">${escapeHtml(pin.notes || "None")}</dd></div>
        <div><dt data-i18n="">Tags</dt><dd>${escapeHtml(pin.tags.join(", ") || "None")}</dd></div>
        <div><dt data-i18n="">Elevation</dt><dd data-i18n="">Unavailable. Display sphere only; no DEM or measured lunar orientation.</dd></div>
        <div><dt data-i18n="">Last edited UTC</dt><dd>${escapeHtml(pin.modified_at_utc)}</dd></div></dl>
        <p data-i18n="">Edit or delete this annotation in Saved places. Coordinate digits preserve your placement, not surveyed precision.</p>
      </section>`;
    }

    function currentBookmark() {
      const at_utc = new Date(simulationClock.tick(Date.now())).toISOString();
      if (selectedSurfacePin && selectedId === "moon") return {name:selectedSurfacePin.name,at_utc,
        target:{kind:"surface",body_id:"moon",latitude_deg:selectedSurfacePin.latitude_deg,longitude_deg_east:selectedSurfacePin.longitude_deg_east}};
      if (selectedMoonFeature && selectedId === "moon") {
        const id = gazetteerId(selectedMoonFeature.link);
        if (!id) throw new Error("This feature has no stable official ID.");
        return {name:selectedMoonFeature.name,at_utc,target:{kind:"lunar_feature",feature_id:id}};
      }
      const satellite = satelliteById(selectedId);
      if (satellite) return {name:satellite.name,at_utc,target:{kind:"catalog",catalog_id:selectedId.replace(/^sat-/,"")}};
      const object = objectIndex.get(selectedId);
      if (!object) throw new Error("Select a loaded body, feature or satellite first.");
      return {name:object.name,at_utc,target:{kind:"body",body_id:object.object_id}};
    }

    function navigateSurfaceLocation(location, pin = null) {
      if (location.body_id !== "moon") throw new Error("Surface navigation currently supports the Moon only. This saved record is retained.");
      if (!objectIndex.has("moon")) throw new Error("Moon data is not available yet.");
      const orientation = cameraAnglesForLunarNormal(lunarSurfaceNormal(location.latitude_deg,location.longitude_deg_east));
      select("moon",{preserveScreen:false});
      selectedSurfacePin = pin;
      prioritizeSelectedPin();
      camera.yaw = orientation.yaw; camera.pitch = orientation.pitch; camera.roll = orientation.roll;
      cameraRotationCache = {key:""};
      camera.zoom = (500 / 5.4) ** 2;
      centerObjectInViewport("moon");
      moonLabelLayoutCache = {key:"",candidates:[],maxLabels:0};
      renderDetails(); draw();
    }

    async function navigateSavedPlace(record) {
      if (record.kind === "surface_annotation") {navigateSurfaceLocation(record,record);return;}
      const target = record.target;
      if (target.kind === "catalog") {
        location.assign(makeShareLink(location.origin,{object:target.catalog_id,atUtc:record.at_utc},"catalog")); return;
      }
      if (target.kind === "body" && !objectIndex.has(target.body_id)) throw new Error("This body is unavailable in the installed catalog. The bookmark was kept.");
      if (target.kind === "surface" && target.body_id !== "moon") throw new Error("Surface navigation currently supports the Moon only. The bookmark was kept.");
      const feature = target.kind === "lunar_feature" ? moonSearchRecords.find(item => gazetteerId(item.link) === target.feature_id) : null;
      if (target.kind === "lunar_feature" && !feature) throw new Error("Official lunar labels are unavailable or still loading. Retry after they load; the bookmark was kept.");
      if (record.at_utc) {
        readShareLink("?object=moon&at=" + encodeURIComponent(record.at_utc)); // Validate the viewer's supported UTC range before changing its clock.
        simulationClock.setTime(Date.parse(record.at_utc),Date.now()); simulationClock.pause(Date.now());
        renderSimulationClock();
        // A pending earlier clock request must finish before evaluating the bookmarked UTC.
        for (let attempt=0; simulationFetchInFlight && attempt<100; attempt++) await new Promise(resolve => setTimeout(resolve,50));
        if (simulationFetchInFlight) throw new Error("An earlier calculation is still busy. Retry opening the bookmark.");
        await loadSimulationState(true); void loadOrbitTrails();
      }
      if (target.kind === "body") navigateToObjectFromSearch(target.body_id);
      else if (feature) navigateToMoonFeature(feature);
      else navigateSurfaceLocation(target);
    }

    function renderSelectedMoonFeatureDetails() {
      if (!selectedMoonFeature || selectedId !== "moon") return "";
      const feature = selectedMoonFeature;
      const source = feature.link
        ? `<a href="${escapeHtml(feature.link)}" target="_blank" rel="noreferrer">${escapeHtml(feature.sourceAuthority)}</a>`
        : escapeHtml(feature.sourceAuthority);
      return `<section class="motion-details">
        <h3 data-i18n="">Selected lunar feature</h3>
        <span class="badge" data-i18n="">Official IAU name</span>
        <dl>
          <div><dt data-i18n="">Name</dt><dd>${escapeHtml(feature.name)}</dd></div>
          <div><dt data-i18n="">Feature type</dt><dd>${escapeHtml(feature.type)}</dd></div>
          <div><dt data-i18n="">Diameter</dt><dd>${feature.diameterKm.toLocaleString(undefined, { maximumFractionDigits: 3 })} km</dd></div>
          <div><dt data-i18n="">Coordinates</dt><dd>${feature.lat.toFixed(4)} deg planetocentric latitude; ${feature.lon.toFixed(4)} deg east-positive longitude</dd></div>
          <div><dt data-i18n="">Approval</dt><dd>${escapeHtml(feature.approvalStatus)}${feature.approvalDate ? " on " + escapeHtml(feature.approvalDate) : ""}</dd></div>
          ${feature.quadName ? `<div><dt data-i18n="">Lunar quadrangle</dt><dd>${escapeHtml(feature.quadName)}</dd></div>` : ""}
          ${feature.origin ? `<div><dt data-i18n="">Name origin</dt><dd>${escapeHtml(feature.origin)}</dd></div>` : ""}
          <div><dt data-i18n="">Authority</dt><dd>${source}</dd></div>
        </dl>
        <p class="motion-note" data-i18n="">The gold target is a display marker on the spherical Moon. Coordinates remain planetocentric latitude and east-positive longitude from the USGS/IAU Gazetteer.</p>
      </section>`;
    }

    function renderDetails() {
      const object = objects.find((entry) => entry.object_id === selectedId);
      if (!object) {
        const satellite = satelliteById(selectedId);
        if (satellite) {
          renderSatelliteDetails(satellite);
          return;
        }
        details.className = "empty";
        uiText(details, "No object selected.");
        return;
      }

      const metadata = smallBodyMetadata.get(object.object_id);
      const moonPhase = object.object_id === "moon" ? lunarPhase() : null;
      const physical = metadata?.physical_parameters?.slice(0, 6).map((parameter) => {
        const units = parameter.units ? ` ${escapeHtml(parameter.units)}` : "";
        const reference = parameter.reference ? ` (${escapeHtml(parameter.reference)})` : "";
        return `<div><dt>${escapeHtml(parameter.title || parameter.name)}</dt><dd>${escapeHtml(parameter.value)}${units}${reference}</dd></div>`;
      }).join("") || "";

      const timeBehavior = isFixedReference(object) ? describeBodyData(object) : object.time_mode === "simulation"
        ? `Clock-driven ${object.data_quality.label} state evaluated at the listed vector epoch, which can lag the clock.`
        : object.time_mode === "parent-relative-snapshot"
          ? "Cached scientific vector. Only the marker is translated with its clock-driven parent using the cached parent-relative offset."
          : "Cached snapshot fixed at its listed scientific-vector epoch.";
      const epochLabel = object.time_mode === "simulation" ? "Simulation epoch" : "Scientific vector epoch";

      details.className = "";
      details.innerHTML = `<dl>
        <div><dt data-i18n="">Name</dt><dd>${escapeHtml(object.name)}</dd></div>
        <div><dt data-i18n="">object_id</dt><dd><code>${escapeHtml(object.object_id)}</code></dd></div>
        <div><dt data-i18n="">Type</dt><dd>${escapeHtml(object.object_type)}</dd></div>
        <div><dt data-i18n="">Time behavior</dt><dd data-i18n="">${escapeHtml(timeBehavior)}</dd></div>
        <div><dt data-i18n="">Quality</dt><dd>${escapeHtml(object.data_quality.label)} - ${escapeHtml(object.data_quality.tier)}</dd></div>
        <div><dt data-i18n="">Source</dt><dd><a href="${escapeHtml(object.source.provider_url)}" target="_blank" rel="noreferrer">${escapeHtml(object.source.provider)}</a></dd></div>
        <div><dt data-i18n="">${epochLabel}</dt><dd>${escapeHtml(object.state_vector.epoch_utc)}</dd></div>
        ${object.time_mode === "simulation" && simulationState ? `<div><dt data-i18n="">Computational timescale</dt><dd>${escapeHtml(simulationState.computational_timescale)}</dd></div>` : ""}
        <div><dt data-i18n="">Reference frame</dt><dd>${escapeHtml(object.state_vector.reference_frame)}</dd></div>
        ${object.state_vector.target_definition ? `<div><dt data-i18n="">Ephemeris target</dt><dd>${escapeHtml(object.state_vector.target_definition)}</dd></div>` : ""}
        <div><dt data-i18n="">Position vector</dt><dd>${vector(object.state_vector.position_km)}</dd></div>
        <div><dt data-i18n="">Velocity vector</dt><dd>${velocity(object.state_vector.velocity_km_s)}</dd></div>
        <div><dt data-i18n="">Distance from Sun</dt><dd>${km(object.state_vector.distance_from_sun_km)}</dd></div>
        <div><dt data-i18n="">Distance from Earth</dt><dd>${km(object.state_vector.distance_from_earth_km)}</dd></div>
        <div><dt data-i18n="">Last cached sync</dt><dd>${isFixedReference(object) ? `<span data-i18n="">Not available yet</span>` : escapeHtml(object.last_synced_at_utc)}</dd></div>
        ${moonPhase ? `<div><dt data-i18n="">Lunar phase</dt><dd data-i18n="">${escapeHtml(moonPhase.phaseName)}</dd></div><div><dt data-i18n="">Illumination</dt><dd data-i18n="">${(moonPhase.illuminatedFraction * 100).toFixed(1)}% illuminated</dd></div><div><dt data-i18n="">Lunar cycle age</dt><dd>${moonPhase.ageDays.toFixed(2)} days; elongation ${moonPhase.elongation.toFixed(1)} deg</dd></div>` : ""}
        ${metadata ? `<div><dt data-i18n="">SBDB orbit class</dt><dd>${escapeHtml(metadata.orbit_class || "not listed")}</dd></div>` : ""}
        ${physical}
      </dl>
      ${renderSelectedMoonFeatureDetails()}
      ${renderSelectedSurfacePinDetails()}
      ${renderCompositionDetails(object)}
      ${renderMotionDetails(object)}`;
      const dataBasis = document.createElement("p");
      dataBasis.id = "dataBasis";
      uiDiagnostic(dataBasis, describeBodyData(object, {calculationFailed: simulationCalculationFailed}));
      details.prepend(dataBasis);
      const caveats = [...new Set([
        ...(object.state_vector.known_limitations || []),
        ...(object.time_mode === "simulation" ? simulationState?.limitations || [] : []),
        ...(object.time_mode === "simulation" && simulationState?.fallback_reason ? [simulationState.fallback_reason] : []),
      ])];
      const provenance=document.createElement("section");
      provenance.className="source-diagnostics";
      provenance.innerHTML = '<h3 data-i18n="">Precision and interpretation</h3>' + diagnosticHtml(object.data_quality.summary)
        + caveats.map(value => diagnosticHtml(value)).join("");
      details.append(provenance);
    }

    function renderSyncStatus(payload) {
      if (!payload) {
        uiText(syncStatus, "Status unavailable.");
        return;
      }
      const completed = payload.last_successful_sync_at_utc || payload.last_sync_completed_at_utc || "never";
      uiText(syncStatus, `${payload.status}; ${payload.object_count} objects; last successful sync: ${completed}. ${payload.message}`);
    }

    function select(objectId, options = {}) {
      if (objectId !== "moon" && savedPlaces?.placingPin) savedPlaces.cancelPlacement();
      if (!options.preservePersonalPin) selectedSurfacePin = null;
      recordEvent("object_selected");
      const preserveScreen = options.preserveScreen !== false;
      const before = preserveScreen ? screenPointForObject(objectId) : null;
      if (objectId !== "moon" || !options.preserveMoonFeature) {
        selectedMoonFeature = null;
      }
      selectedId = objectId;
      motionDetailsId = options.showMotionDetails ? objectId : null;
      renderList();
      renderDetails();
      renderTransitEstimate();
      if (before) {
        const after = screenPointForObject(objectId);
        if (after) {
          camera.x += before.x - after.x;
          camera.y += before.y - after.y;
        }
      }
      draw();
    }

    function zoomAt(mouseX, mouseY, nextZoom) {
      const oldZoom = camera.zoom;
      nextZoom = clamp(nextZoom, 0.05, MAX_ZOOM);
      if (nextZoom === oldZoom) return;
      const centerX = canvas.clientWidth / 2 + camera.x;
      const centerY = canvas.clientHeight / 2 + camera.y;
      const beforeX = mouseX - centerX;
      const beforeY = mouseY - centerY;
      camera.zoom = nextZoom;
      camera.x = mouseX - canvas.clientWidth / 2 - beforeX * (nextZoom / oldZoom);
      camera.y = mouseY - canvas.clientHeight / 2 - beforeY * (nextZoom / oldZoom);
    }

    function focusObject(objectId) {
      select(objectId, { preserveScreen: true });
      const point = screenPointForObject(objectId);
      if (!point) return;
      const minimumZoom = satelliteById(objectId) ? SATELLITE_FOCUS_ZOOM : FOCUS_ZOOM;
      zoomAt(point.x, point.y, Math.min(MAX_ZOOM, Math.max(camera.zoom, minimumZoom)));
      draw();
    }

    function centerObjectInViewport(objectId) {
      const point = screenPointForObject(objectId);
      if (!point) return;
      camera.x += canvas.clientWidth / 2 - point.x;
      camera.y += canvas.clientHeight / 2 - point.y;
    }

    function navigateToObjectFromSearch(objectId) {
      const isSatellite = Boolean(satelliteById(objectId));
      select(objectId, { preserveScreen: false });
      camera.zoom = isSatellite ? SATELLITE_FOCUS_ZOOM : FOCUS_ZOOM;
      centerObjectInViewport(objectId);
      draw();
    }

    function navigateToMoonFeature(feature) {
      if (!feature?.normal) return;
      const orientation = cameraAnglesForLunarNormal(feature.normal);
      if (!orientation) return;

      selectedMoonFeature = feature;
      showMoonLabels = true;
      showMoonLabelsInput.checked = true;
      select("moon", { preserveScreen: false, preserveMoonFeature: true });

      camera.yaw = orientation.yaw;
      camera.pitch = orientation.pitch;
      camera.roll = orientation.roll;
      cameraRotationCache = { key: "" };

      const diameterKm = Math.max(1, feature.diameterKm);
      const targetMoonRadiusPx = clamp(100 * 1737.4 / diameterKm, 360, 1600);
      camera.zoom = clamp((targetMoonRadiusPx / 5.4) ** 2, FOCUS_ZOOM, 100000);
      centerObjectInViewport("moon");
      moonLabelLayoutCache = { key: "", candidates: [], maxLabels: 0 };
      renderDetails();
      draw();
    }

    function resetCamera() {
      selectedSurfacePin = null;
      selectedMoonFeature = null;
      camera = { x: 0, y: 0, zoom: 1, pitch: 0, yaw: 0, roll: 0 };
      renderDetails();
      draw();
    }


    function hitTestSatellite(x, y) {
      if (!showSatellites) return null;
      return [...satellitePlotted].reverse().find((point) => {
        const markerHit = Math.hypot(point.x - x, point.y - y) <= point.radius + 7;
        const labelHit = point.labelRect
          && x >= point.labelRect.left
          && x <= point.labelRect.right
          && y >= point.labelRect.top
          && y <= point.labelRect.bottom;
        return markerHit || labelHit;
      }) || null;
    }

    function hitTest(x, y) {
      return [...plotted].reverse().find((point) => {
        const circleHit = Math.hypot(point.x - x, point.y - y) <= (point.visualRadius ?? point.radius) + 8;
        const labelHit = point.labelRect && x >= point.labelRect.left && x <= point.labelRect.right && y >= point.labelRect.top && y <= point.labelRect.bottom;
        return circleHit || labelHit;
      }) || null;
    }

    function keyboardTargetConsumesNavigation(target) {
      if (!(target instanceof HTMLElement)) return false;
      const tagName = target.tagName.toLowerCase();
      return target.isContentEditable || ["input", "select", "textarea", "button"].includes(tagName);
    }

    window.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && savedPlaces?.placingPin) {
        savedPlaces.cancelPlacement(); event.preventDefault(); return;
      }
      if (keyboardTargetConsumesNavigation(event.target) || event.altKey || event.ctrlKey || event.metaKey) return;

      if (event.code === "Space") {
        if (event.repeat || !objects.some((object) => object.object_id === "sun")) return;
        event.preventDefault();
        select("sun", { preserveScreen: true });
        return;
      }

      if (selectedId !== "moon" || !["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(event.key)) return;
      event.preventDefault();
      const step = event.shiftKey ? 120 : 44;
      if (event.key === "ArrowLeft") camera.x += step;
      if (event.key === "ArrowRight") camera.x -= step;
      if (event.key === "ArrowUp") camera.y += step;
      if (event.key === "ArrowDown") camera.y -= step;
      requestDraw();
    });

    canvas.addEventListener("contextmenu", (event) => event.preventDefault());

    canvas.addEventListener("pointerdown", (event) => {
      canvas.setPointerCapture(event.pointerId);
      const mode = event.button === 2 ? "rotate" : "pan";
      canvas.classList.toggle("rotating", mode === "rotate");
      canvas.classList.toggle("panning", mode === "pan");
      isInteracting = true;
      drag = {
        mode,
        pointerId: event.pointerId,
        startX: event.clientX,
        startY: event.clientY,
        cameraX: camera.x,
        cameraY: camera.y,
        cameraPitch: camera.pitch,
        cameraYaw: camera.yaw,
        cameraRoll: camera.roll,
        moved: false,
      };
    });

    canvas.addEventListener("pointermove", (event) => {
      if (!drag) {
        const rect = canvas.getBoundingClientRect();
        const x = event.clientX - rect.left;
        const y = event.clientY - rect.top;
        canvas.style.cursor = savedPlaces?.placingPin ? "crosshair" : hitTestPersonalPin(x,y) || hitTestVelocityArrow(x, y) || hitTestSatellite(x, y) || hitTest(x, y) ? "pointer" : "grab";
        return;
      }
      if (drag.pointerId !== event.pointerId) return;
      const dx = event.clientX - drag.startX;
      const dy = event.clientY - drag.startY;
      if (Math.hypot(dx, dy) > 3) drag.moved = true;
      if (drag.mode === "rotate") {
        const anchorBefore = screenPointForObject(selectedId);
        const rotationScale = 0.22;
        camera.pitch = normalizeSignedDegrees(drag.cameraPitch - dy * rotationScale);
        if (event.shiftKey) {
          camera.roll = normalizeSignedDegrees(drag.cameraRoll + dx * rotationScale);
        } else {
          camera.yaw = normalizeSignedDegrees(drag.cameraYaw + dx * rotationScale);
        }
        const anchorAfter = screenPointForObject(selectedId);
        if (anchorBefore && anchorAfter) {
          camera.x += anchorBefore.x - anchorAfter.x;
          camera.y += anchorBefore.y - anchorAfter.y;
        }
      } else {
        camera.x = drag.cameraX + dx;
        camera.y = drag.cameraY + dy;
      }
      requestDraw();
    });

    canvas.addEventListener("pointerup", (event) => {
      if (!drag || drag.pointerId !== event.pointerId) return;
      const wasDrag = drag.moved;
      const mode = drag.mode;
      drag = null;
      isInteracting = false;
      canvas.classList.remove("panning", "rotating");
      if (wasDrag || mode !== "pan") {
        draw();
        return;
      }
      const rect = canvas.getBoundingClientRect();
      const x = event.clientX - rect.left;
      const y = event.clientY - rect.top;
      if (savedPlaces?.placingPin) {
        const moonDisc = plotted.find(point => point.object.object_id === "moon");
        if (selectedId !== "moon" || !moonDisc?.isVisible || moonDisc.visualRadius < 36) {
          savedPlaces.status("Select and zoom into the Moon before placing a surface pin."); draw(); return;
        }
        const coordinates = pickLunarCoordinates(x,y,moonDisc,inverseRotateRelative);
        if (coordinates) savedPlaces.newPin(coordinates);
        else savedPlaces.status("Click inside the visible Moon disc. No pin was created.");
        draw(); return;
      }
      const personalPin = hitTestPersonalPin(x,y);
      if (personalPin) {
        selectedSurfacePin = personalPin.record;
        prioritizeSelectedPin();
        select("moon",{preserveScreen:true,preservePersonalPin:true});
        return;
      }
      const arrowHit = hitTestVelocityArrow(x, y);
      if (arrowHit) {
        select(arrowHit.object.object_id, { preserveScreen: true, showMotionDetails: true });
        return;
      }
      const satelliteHit = hitTestSatellite(x, y);
      if (satelliteHit) {
        select(satelliteHit.satellite.object_id, { preserveScreen: true });
        return;
      }
      const hit = hitTest(x, y);
      if (hit) {
        select(hit.object.object_id, { preserveScreen: true });
      } else {
        draw();
      }
    });

    canvas.addEventListener("pointercancel", () => {
      drag = null;
      isInteracting = false;
      canvas.classList.remove("panning", "rotating");
      draw();
    });

    canvas.addEventListener("dblclick", (event) => {
      const rect = canvas.getBoundingClientRect();
      const x = event.clientX - rect.left;
      const y = event.clientY - rect.top;
      const arrowHit = hitTestVelocityArrow(x, y);
      if (arrowHit) {
        focusObject(arrowHit.object.object_id);
        return;
      }
      const satelliteHit = hitTestSatellite(x, y);
      if (satelliteHit) {
        focusObject(satelliteHit.satellite.object_id);
        return;
      }
      const hit = hitTest(x, y);
      if (hit) focusObject(hit.object.object_id);
    });

    canvas.addEventListener("wheel", (event) => {
      event.preventDefault();
      const rect = canvas.getBoundingClientRect();
      const mouseX = event.clientX - rect.left;
      const mouseY = event.clientY - rect.top;
      const zoomFactor = event.deltaY < 0 ? 1.55 : 0.68;
      zoomAt(mouseX, mouseY, camera.zoom * zoomFactor);
      requestDraw();
    }, { passive: false });

    resetCameraButton.addEventListener("click", resetCamera);
    zoomSelectedButton.addEventListener("click", () => focusObject(selectedId));
    toggleSimulationButton.addEventListener("click", () => {
      const wallTimeMs = Date.now();
      if (simulationClock.running) {
        simulationClock.pause(wallTimeMs);
      } else {
        simulationClock.resume(wallTimeMs);
      }
      renderSimulationClock();
      void loadSimulationState(true);
    });
    returnToNowButton.addEventListener("click", () => {
      const wallTimeMs = Date.now();
      simulationClock.setRate(1, wallTimeMs);
      simulationClock.returnToNow(wallTimeMs);
      simulationClock.resume(wallTimeMs);
      renderSimulationClock();
      void loadSimulationState(true);
      void loadOrbitTrails();
    });
    simulationRateInput.addEventListener("change", () => {
      simulationClock.setRate(Number(simulationRateInput.value), Date.now());
      renderSimulationClock();
      void loadSimulationState(true);
    });
    setSimulationTimeButton.addEventListener("click", () => {
      try {
        const requestedTimeMs = parseUtcDateTimeInput(simulationDateTimeInput.value);
        if (requestedTimeMs < MODEL_MINIMUM_TIME_MS || requestedTimeMs > MODEL_MAXIMUM_TIME_MS) {
          throw new Error("The viewer supports dates from 1800 through 2050.");
        }
        const wallTimeMs = Date.now();
        simulationClock.setTime(requestedTimeMs, wallTimeMs);
        simulationClock.pause(wallTimeMs);
        renderSimulationClock();
        void loadSimulationState(true);
        void loadOrbitTrails();
      } catch (error) {
        uiText(simulationStatus, `UTC time was not changed. ${error}`);
      }
    });
    simulationDateTimeInput.addEventListener("keydown", (event) => {
      if (event.key !== "Enter") return;
      event.preventDefault();
      setSimulationTimeButton.click();
    });
    manualSyncButton.addEventListener("click", async () => {
      manualSyncButton.disabled = true;
      uiText(manualSyncButton, "Syncing...");
      try {
        const response = await fetch("/api/sync", { method: "POST" });
        const payload = await response.json();
        renderSyncStatus(payload.sync_status);
        await loadObjects();
        void loadCatalogCoverage();
        await loadSimulationState(true);
        await loadOrbitTrails();
      } catch (error) {
        uiText(syncStatus, `Manual sync failed: ${error}`);
      } finally {
        manualSyncButton.disabled = false;
        uiText(manualSyncButton, "Manual sync");
      }
    });
    objectSearchInput.addEventListener("input", () => {
      objectFilter = normalizeSearchText(objectSearchInput.value);
      renderList();
      renderUniversalSearchResults();
      if (objectFilter.length >= 2) void ensureSatellitesForSearch();
    });
    objectSearchInput.addEventListener("focus", renderUniversalSearchResults);
    objectSearchInput.addEventListener("keydown", (event) => {
      if (event.key === "ArrowDown") {
        event.preventDefault();
        if (universalSearchResults.hidden) renderUniversalSearchResults();
        else setActiveSearchResult(activeSearchResultIndex + 1);
        return;
      }
      if (event.key === "ArrowUp") {
        event.preventDefault();
        if (universalSearchResults.hidden) renderUniversalSearchResults();
        else setActiveSearchResult(activeSearchResultIndex - 1);
        return;
      }
      if (event.key === "Enter" && activeSearchResultIndex >= 0) {
        event.preventDefault();
        chooseSearchResult(visibleSearchResults[activeSearchResultIndex]);
        return;
      }
      if (event.key === "Escape") {
        event.preventDefault();
        closeUniversalSearch();
      }
    });
    document.addEventListener("pointerdown", (event) => {
      if (!universalSearchElement.contains(event.target)) closeUniversalSearch();
    });
    transitOriginInput.addEventListener("change", renderTransitEstimate);
    transitDestinationInput.addEventListener("change", renderTransitEstimate);
    transitSpeedInput.addEventListener("input", renderTransitEstimate);
    objectSortModeInput.value = sortMode;
    showLightYearGridInput.addEventListener("change", () => {
      showLightYearGrid = showLightYearGridInput.checked;
      draw();
    });
    showLightYearShellsInput.addEventListener("change", () => {
      showLightYearShells = showLightYearShellsInput.checked;
      draw();
    });
    showVelocityArrowsInput.addEventListener("change", () => {
      showVelocityArrows = showVelocityArrowsInput.checked;
      if (!showVelocityArrows) motionDetailsId = null;
      renderDetails();
      draw();
    });
    showNorthMarkersInput.addEventListener("change", () => {
      showNorthMarkers = showNorthMarkersInput.checked;
      draw();
    });
    showMoonTextureInput.addEventListener("change", () => {
      showMoonTexture = showMoonTextureInput.checked;
      draw();
    });
    showMoonLabelsInput.addEventListener("change", () => {
      showMoonLabels = showMoonLabelsInput.checked;
      draw();
    });
    showAsteroidBeltInput.addEventListener("change", () => {
      showAsteroidBelt = showAsteroidBeltInput.checked;
      if (showAsteroidBelt && !asteroidBelt) loadAsteroidBelt();
      draw();
    });
    objectSortModeInput.addEventListener("change", () => {
      sortMode = objectSortModeInput.value;
      if (sortMode === "custom") ensureCustomOrder();
      saveSortPreferences();
      renderList();
    });
    showSatellitesInput.addEventListener("change", () => {
      showSatellites = showSatellitesInput.checked;
      if (showSatellites && satellites.length === 0) loadSatellites();
      else if (showSatellites && showSatelliteTracks && satelliteTracks.length === 0) loadSatelliteTracks();
      draw();
    });
    showSatelliteFlagsInput.addEventListener("change", () => {
      showSatelliteFlags = showSatelliteFlagsInput.checked;
      satelliteLabelWidthCache = new Map();
      draw();
    });
    showSatelliteTracksInput.addEventListener("change", () => {
      showSatelliteTracks = showSatelliteTracksInput.checked;
      if (showSatellites && showSatelliteTracks && satelliteTracks.length === 0) loadSatelliteTracks();
      draw();
    });

    async function fetchJson(url, options) {
      const response = await fetch(url, options);
      if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
      return response.json();
    }

    function renderSimulationClock() {
      const wallTimeMs = Date.now();
      const simulationTimeMs = simulationClock.tick(wallTimeMs);
      const isoTimestamp = new Date(simulationTimeMs).toISOString();
      simulationTimeElement.dateTime = isoTimestamp;
      uiText(simulationTimeElement, isoTimestamp.replace(".000Z", "Z"));
      uiText(toggleSimulationButton, simulationClock.running ? "Pause" : "Resume");
      simulationRateInput.value = String(simulationClock.rate);
      if (document.activeElement !== simulationDateTimeInput) {
        simulationDateTimeInput.value = formatUtcDateTimeInput(simulationTimeMs);
      }
    }

    function applySimulationState(payload, { render = true } = {}) {
      const shouldRefreshCatalog = simulationState === null;
      simulationState = payload;
      const providerLabel = payload.objects[0]?.data_quality?.label || payload.model_id;
      const fallbackSuffix = payload.fallback_reason ? " · fallback" : "";
      uiText(ephemerisProviderBadge, `${providerLabel}${payload.offline ? " · offline" : ""}${fallbackSuffix}`);
      ephemerisProviderBadge.title = `Provider: ${payload.provider_id}; model: ${payload.model_id}; timescale: ${payload.computational_timescale}${payload.fallback_reason ? `; fallback reason: ${payload.fallback_reason}` : ""}`;
      const modeledById = new Map(
        payload.objects.map((object) => [object.object_id, object]),
      );
      objects = snapshotObjects.map((snapshot) => {
        const modeled = modeledById.get(snapshot.object_id);
        if (!modeled) {
          return {
            ...snapshot,
            display_position_km: null,
            time_mode: "snapshot",
          };
        }
        return {
          ...snapshot,
          source: modeled.source,
          data_quality: modeled.data_quality,
          state_vector: modeled.state_vector,
          snapshot_epoch_utc: snapshot.state_vector.epoch_utc,
          display_position_km: null,
          time_mode: "simulation",
          reference_parent: null,
          reference_only: false,
        };
      });
      objectIndex = new Map(objects.map((object) => [object.object_id, object]));

      // Keep cached moons visually attached to a clock-driven parent without
      // changing or relabeling their scientific state vectors.
      for (const object of objects) {
        const parentId = NATURAL_SATELLITE_PARENT.get(object.object_id);
        if (!parentId || object.time_mode === "simulation" || isFixedReference(object)) continue;
        const snapshot = snapshotObjectIndex.get(object.object_id);
        const snapshotParent = snapshotObjectIndex.get(parentId);
        const currentParent = objectIndex.get(parentId);
        if (!snapshot || !snapshotParent || currentParent?.time_mode !== "simulation") continue;
        const relative = referenceOffsetKm(snapshot, parentId, snapshotParent);
        if (!relative) continue;
        const parentPosition = currentParent.state_vector.position_km;
        object.display_position_km = {
          x_km: parentPosition.x_km + relative.x_km,
          y_km: parentPosition.y_km + relative.y_km,
          z_km: parentPosition.z_km + relative.z_km,
        };
        object.time_mode = "parent-relative-snapshot";
      }

      objects = placeReferenceObjects(objects);
      objectIndex = new Map(objects.map((object) => [object.object_id, object]));

      rebuildSatelliteGeometryCaches();
      rebuildOrbitTrailGeometryCache();
      if (!render) return;
      if (shouldRefreshCatalog) renderList();
      renderDetails();
      renderTransitEstimate();
      draw();
    }

    async function loadSimulationState(force = false) {
      const wallTimeMs = Date.now();
      if (simulationFetchInFlight) return;
      if (!force && (document.hidden || wallTimeMs - lastSimulationFetchWallTimeMs < (pilot.public_mode ? 5000 : 1000))) return;
      simulationFetchInFlight = true;
      lastSimulationFetchWallTimeMs = wallTimeMs;
      const requestedAtUtc = new Date(simulationClock.tick(wallTimeMs)).toISOString();
      uiText(simulationStatus, "Calculating major-planet state...");
      try {
        const payload = await fetchJson(
          "/api/simulation/state?at_utc=" + encodeURIComponent(requestedAtUtc),
        );
        simulationCalculationFailed = false;
        applySimulationState(payload);
        const calculationEpoch = payload.julian_date_tdb == null
          ? `JD(UTC) ${payload.julian_date_utc.toFixed(6)}`
          : `JD(TDB) ${payload.julian_date_tdb.toFixed(6)}`;
        const fallbackStatus = payload.fallback_reason ? ` Fallback reason: ${payload.fallback_reason}` : "";
        uiText(simulationStatus, `Clock model active: ${payload.objects.length} bodies at ${calculationEpoch} via ${payload.provider_id}.${fallbackStatus}`);
      } catch (error) {
        simulationCalculationFailed = true;
        uiText(simulationStatus, `Time-aware state unavailable; retained the last successful state or cached snapshots. ${error}`);
        renderDetails();
      } finally {
        simulationFetchInFlight = false;
      }
    }

    function updateSimulationClock() {
      // Some display/emulation transitions change density without a resize or media-query event.
      if (canvasPixelRatio !== Math.min(window.devicePixelRatio || 1, 2)) scheduleResize();
      const wallTimeMs = Date.now();
      simulationClock.tick(wallTimeMs);
      renderSimulationClock();
      if (simulationClock.running) {
        void loadSimulationState();
      }
    }

    async function loadObjects() {
      const payload = await fetchJson("/api/objects");
      snapshotObjects = payload.objects.sort((a, b) => a.sort_order - b.sort_order);
      snapshotObjectIndex = new Map(
        snapshotObjects.map((object) => [object.object_id, object]),
      );
      rebuildUniversalSearchCandidates();
      updateSearchStatus();
      if (simulationState) {
        applySimulationState(simulationState, { render: false });
      } else {
        objects = placeReferenceObjects(snapshotObjects.map((object) => ({
          ...object,
          display_position_km: null,
          time_mode: "snapshot",
        })));
        objectIndex = new Map(objects.map((object) => [object.object_id, object]));
        rebuildSatelliteGeometryCaches();
      }
      if (!objects.some((object) => object.object_id === selectedId) && !satelliteById(selectedId)) {
        selectedId = objects[0]?.object_id || "sun";
      }
      renderList();
      renderDetails();
      renderTransitOptions();
      renderTransitEstimate();
      resize();
    }

    async function loadSyncStatus() {
      try {
        renderSyncStatus(await fetchJson("/api/sync/status"));
      } catch (error) {
        uiText(syncStatus, `Status unavailable: ${error}`);
      }
    }

    async function loadOrbitTrails() {
      const requestToken = ++orbitTrailRequestToken;
      const requestedAtUtc = new Date(simulationClock.tick(Date.now())).toISOString();
      uiText(orbitTrailStatus, "Sampling major-body trajectories from the active ephemeris provider...");
      orbitTrails = [];
      rebuildOrbitTrailGeometryCache();
      draw();

      let majorPayload;
      try {
        majorPayload = await fetchJson(
          "/api/orbits?objects=" + MAJOR_TRAJECTORY_IDS
            + "&at_utc=" + encodeURIComponent(requestedAtUtc),
        );
      } catch (error) {
        if (requestToken !== orbitTrailRequestToken) return;
        uiText(orbitTrailStatus, "Major-body trajectories unavailable: " + error);
        console.warn("Major-body trajectories unavailable", error);
        return;
      }
      if (requestToken !== orbitTrailRequestToken) return;

      orbitTrails = majorPayload.trails;
      rebuildOrbitTrailGeometryCache();
      draw();

      const majorProvider = majorPayload.trails[0]?.data_quality?.label
        || simulationState?.model_id
        || "selected provider";
      const majorWarnings = majorPayload.warnings || [];
      const warningText = majorWarnings.length
        ? " " + majorWarnings.join(" ")
        : "";
      uiText(orbitTrailStatus, majorPayload.trails.length
        + " major trajectories via " + majorProvider
        + ", centered on " + majorPayload.requested_at_utc
        + ". Loading supplemental Horizons trails..."
        + warningText);

      if (pilot.public_mode) {
        uiText(orbitTrailStatus, majorPayload.trails.length + " local major-body trajectories via " + majorProvider
          + ", centered on " + majorPayload.requested_at_utc + ". Supplemental remote trails are disabled in the public pilot." + warningText);
        return;
      }

      try {
        const supplementalPayload = await fetchJson(
          "/api/orbits?objects=" + SUPPLEMENTAL_TRAJECTORY_IDS
            + "&at_utc=" + encodeURIComponent(requestedAtUtc),
        );
        if (requestToken !== orbitTrailRequestToken) return;
        orbitTrails = [...majorPayload.trails, ...supplementalPayload.trails];
        rebuildOrbitTrailGeometryCache();
        draw();
        const supplementalWarnings = supplementalPayload.warnings || [];
        const allWarnings = [...majorWarnings, ...supplementalWarnings];
        uiText(orbitTrailStatus, majorPayload.trails.length
          + " major trajectories via " + majorProvider
          + "; " + supplementalPayload.trails.length
          + " supplemental trajectories via JPL Horizons; centered on "
          + majorPayload.requested_at_utc
          + (allWarnings.length ? ". " + allWarnings.join(" ") : "."));
      } catch (error) {
        if (requestToken !== orbitTrailRequestToken) return;
        uiText(orbitTrailStatus, majorPayload.trails.length
          + " major trajectories via " + majorProvider
          + "; supplemental Horizons trails unavailable. " + error);
        console.warn("Supplemental orbit trails unavailable", error);
      }
    }

    async function loadAsteroidBelt() {
      try {
        asteroidBelt = await fetchJson("/api/asteroid-belt?particles=900");
        asteroidBeltWorldCache = (asteroidBelt.particles || []).map((particle) => ({
          world: worldForPosition(particle.position_km),
          weight: particle.weight ?? 0.5,
        }));
        draw();
      } catch (error) {
        console.warn("Asteroid belt guide unavailable", error);
      }
    }
    async function loadSmallBodyMetadata() {
      if (pilot.public_mode) return;
      try {
        const payload = await fetchJson("/api/small-bodies");
        smallBodyMetadata = new Map(payload.bodies.map((body) => [body.object_id, body]));
        renderDetails();
      } catch (error) {
        console.warn("Small-body metadata unavailable", error);
      }
    }

    async function loadSatellites() {
      if (!satelliteOverlayAllowed() || satelliteLoadInFlight) return;
      satelliteLoadInFlight = true;
      const status = document.getElementById("satelliteLayerStatus");
      status.hidden = false;
      uiText(status, "Loading satellites...");
      try {
        const payload = await fetchJson("/api/satellites?limit=144");
        satellites = payload.satellites;
        const satelliteMessage = satellites.length
          ? `${satellites.length} satellites loaded.`
          : "Satellite service unavailable; body and lunar search still work.";
        uiDiagnostic(status, satelliteMessage + (payload.warnings?.length ? " " + payload.warnings.join(" ") : ""));
        rebuildSatelliteGeometryCaches();
        rebuildUniversalSearchCandidates();
        updateSearchStatus();
        renderUniversalSearchResults();
        renderDetails();
        draw();
        if (showSatellites && showSatelliteTracks && satelliteTracks.length === 0 && satellites.length) {
          await loadSatelliteTracks();
        }
      } catch (error) {
        uiText(status, "Satellite service unavailable; body and lunar search still work.");
        updateSearchStatus();
        console.warn("Satellite layer unavailable", error);
      } finally {
        satelliteLoadInFlight = false;
      }
    }

    async function loadSatelliteTracks() {
      if (!satelliteOverlayAllowed() || satelliteTracksInFlight) return;
      satelliteTracksInFlight = true;
      try {
        const payload = await fetchJson("/api/satellites/orbit-tracks?limit=72&samples=72");
        satelliteTracks = payload.tracks;
        rebuildSatelliteGeometryCaches();
        renderDetails();
        draw();
      } catch (error) {
        console.warn("Satellite orbit tracks unavailable", error);
      } finally {
        satelliteTracksInFlight = false;
      }
    }

    async function loadCatalogCoverage() {
      const coverage = document.getElementById("catalogCoverage");
      try {
        uiText(coverage, describeCatalogCoverage(await fetchJson("/api/public-catalog/status")));
      } catch {
        uiText(coverage, "Artificial-object coverage unavailable. Cached planetary viewing is independent of this check.");
      }
    }

    async function boot() {
      onLanguageChange(() => {
        // Locale changes alter presentation only, never the clock or camera pose.
        const expanded = [...list.querySelectorAll("details")].map(node => node.open);
        renderList();
        [...list.querySelectorAll("details")].forEach((node,index) => { if (index < expanded.length) node.open = expanded[index]; });
        rebuildUniversalSearchCandidates();
        renderTransitOptions();
        updateSearchStatus();
        if (!universalSearchResults.hidden) renderUniversalSearchResults();
        renderDetails(); requestDraw();
      });
      savedPlaces = createSavedPlaces(document.getElementById("savedPlaces"), {
        getBookmark: currentBookmark,
        navigate: navigateSavedPlace,
        onPinMode: enabled => {
          if (!enabled) {canvas.style.cursor = "grab";return;}
          if (!objectIndex.has("moon")) throw new Error("Moon data is not loaded yet.");
          if (selectedId !== "moon" || camera.zoom < 4500) {
            navigateToObjectFromSearch("moon");
            camera.zoom = Math.max(camera.zoom,4500);
            centerObjectInViewport("moon"); draw();
          }
          canvas.style.cursor = "crosshair";
        },
        onRecords: records => {
          workspaceRecords = records;
          personalPinCache = records.filter(record => record.kind === "surface_annotation" && record.body_id === "moon")
            .map(record => ({record,normal:lunarSurfaceNormal(record.latitude_deg,record.longitude_deg_east)}));
          if (selectedSurfacePin) selectedSurfacePin = records.find(record => record.id === selectedSurfacePin.id) || null;
          prioritizeSelectedPin();
          rebuildUniversalSearchCandidates(); renderDetails(); requestDraw();
        },
        onSelection: record => {
          if (record.kind === "surface_annotation") selectedSurfacePin = record.body_id === "moon" ? record : null;
          prioritizeSelectedPin();
          renderDetails(); requestDraw();
        },
      });
      savedPlaces.onVisibilityChange(requestDraw);
      document.getElementById("openSavedPlaces").addEventListener("click", () => {
        document.getElementById("workspacePanel").open = true;
        document.getElementById("savedPlaces").scrollIntoView({block:"start"});
      });
      pilot = await configurePilot(document.getElementById("pilotHelp"), "viewer", () => {
        if (selectedSurfacePin && selectedId === "moon") throw new Error("Personal pins are private. Export a backup to share them intentionally; the public share link does not include private pin data.");
        const lunar = gazetteerId(selectedMoonFeature?.link);
        if (selectedMoonFeature && !lunar) throw new Error("This lunar record has no stable official identifier; select the Moon to share the body instead.");
        const satellite = satelliteById(selectedId);
        return makeShareLink(location.origin, {object:satellite ? selectedId.replace(/^sat-/, "") : selectedId, lunar,
          atUtc:new Date(simulationClock.tick(Date.now())).toISOString()}, satellite ? "catalog" : "viewer");
      });
      if (pilot.public_mode) {
        document.getElementById("satelliteModeNotice").hidden = false;
        const restrictedControls = satelliteOverlayAllowed()
          ? ["manualSync"] : ["manualSync", "showSatellites", "showSatelliteTracks", "showSatelliteFlags"];
        document.getElementById("satelliteModeNotice").hidden = satelliteOverlayAllowed();
        if (pilot.desktop_mode && satelliteOverlayAllowed()) {
          uiText(showSatellitesInput.closest("label").querySelector("span"),
            "Show a balanced public CelesTrak satellite sample using CSV/OMM and local SGP4. Loads on request; cached for two hours. Earth-centered TEME estimates, not live measurements.");
        }
        for (const id of restrictedControls) {
          const control = document.getElementById(id);
          control.disabled = true; control.title = "Use the cached public catalog; the host manages refreshes.";
        }
        showSatellites = false;
        showSatellitesInput.checked = false;
      }
      let shared = {};
      try {
        shared = readShareLink(location.search);
        if (shared.atUtc) {
          simulationClock.setTime(Date.parse(shared.atUtc), Date.now());
          simulationClock.pause(Date.now());
        }
      } catch(error) { uiText(document.getElementById("shareStatus"), error.message); }
      moonWebGlRenderer = createMoonWebGlRenderer();
      loadMoonTexture();
      const lunarReady = loadMoonLabels();
      renderSimulationClock();
      rebuildUniversalSearchCandidates();
      updateSearchStatus();
      await loadObjects();
      await loadSyncStatus();
      void loadCatalogCoverage();
      await loadSimulationState(true);
      const privateSavedId = new URLSearchParams(location.hash.slice(1)).get("saved");
      if (privateSavedId) {
        await savedPlaces.ready;
        await lunarReady;
        const record = workspaceRecords.find(item => item.id === privateSavedId);
        if (record) await savedPlaces.navigateRecord(record);
        else savedPlaces.status("This saved item is not in this browser/site's storage. Import its backup first.");
      } else if (shared.lunar) {
        await lunarReady;
        const feature = moonSearchRecords.find(item => gazetteerId(item.link) === shared.lunar);
        if (feature) navigateToMoonFeature(feature);
        else uiText(document.getElementById("shareStatus"), "Shared lunar feature is unavailable in the installed official label dataset.");
      } else if (shared.object) {
        if (objectIndex.has(shared.object)) navigateToObjectFromSearch(shared.object);
        else uiText(document.getElementById("shareStatus"), "Shared object is not present in this host's catalog.");
      }
      window.setInterval(updateSimulationClock, 250);
      if (showAsteroidBelt) void loadAsteroidBelt();
      loadOrbitTrails();
      loadSmallBodyMetadata();
    }

    document.querySelector(".viewer-navigation").addEventListener("click", event => {
      const button = event.target.closest("[data-viewer-section]");
      if (!button) return;
      const section = document.getElementById(button.dataset.viewerSection);
      section.scrollIntoView({block:"start"});
      section.focus({preventScroll:true});
    });
    window.addEventListener("resize", scheduleResize);
    if (typeof ResizeObserver === "function") {
      new ResizeObserver(scheduleResize).observe(canvas.parentElement);
    }
    watchDisplayDensity();
    boot().catch((error) => {
      details.className = "empty";
      uiText(details, `Failed to load Sol System Viewer: ${error}`);
    });
  </script>
</body>
</html>
"""
