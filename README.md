# Star System Viewer

## Windows Download

[Download the Windows x64 ZIP](downloads/Star-System-Viewer-Windows-x64.zip?raw=true).
Extract the entire ZIP and open **Star-System-Viewer.exe**. No Python, Node or Docker installation is needed.
See [Windows prerequisites, checksums and limitations](downloads/README.md).
This is an unsigned test candidate; see the download notes for prerequisites and distribution limitations.

## About SSV

Read the [project introduction, history, and design philosophy](INTRODUCTION.md),
with an [editable Word edition](INTRODUCTION.docx?raw=true) including the creator's preface.

SSV is a local-first civilian visualization of the Solar System with explicit
data provenance, time controls, lunar surface search, public satellite overlays,
and private saved places. It is not mission-navigation software.

SSV-authored code is Apache-2.0. Scientific assets and third-party components
retain their own terms; see [license scope](LICENSING.md) and
[third-party notices](THIRD_PARTY_NOTICES.md).

This source snapshot excludes personal profiles, saved-place backups, databases,
credentials, build outputs, and the development workspace's Git history.
The Windows executable is provided separately under `downloads/`, not in source-only exports.
See [Contributing](CONTRIBUTING.md) for setup and validation,
[scientific source review](docs/release/scientific-asset-review.md) for data limits,
and [Windows packaging](docs/release/windows-release-candidate.md) for the
separate binary-distribution requirements.

For the source-mode desktop prototype, double-click `Start-SSV-Desktop.cmd`
after the one-time setup. It opens the existing viewer in its own WebView2 window,
owns a protected loopback backend and keeps a separate persistent profile.
No Docker or separate browser is needed. This launcher still uses the project's
Python environment. See [setup, cache import, private-data
migration and verification](docs/desktop-prototype.md).

Latest fix: [trajectory endpoint and coverage regression validation](docs/astronomy/trajectory-boundary-validation.md).
UI validation: [2026-09-25 provenance copy and language checks](docs/astronomy/provenance-copy-validation.md).
Release packaging validation: [October 5-6 guarded Linux image, notices and recovery rehearsal](docs/public-pilot-validation.md).
Source-use review: [2026-10-02 findings and unresolved release gates](docs/release/source-use-review-2026-10-02.md).
Provider outreach: private unsent review drafts remain local, outside the proposed source export.
Refresh safety: [update-aware SATCAT checks, persistent CelesTrak stop and operator recovery](docs/release/catalog-refresh-safety.md).
JPL refresh safety: [shared cache, contact configuration and recovery](docs/release/jpl-refresh-safety.md).
Release notice tooling: [verified offline image inventory and its limits](docs/release/software-notices.md).
Earlier private maintenance handoffs remain local, outside the proposed source export.

## Public-pilot preparation

Release packaging now includes the on-demand language dictionaries and a build-time
runtime-asset check that also rejects raw/private/unused packaged files. Owner
commands can inspect backups read-only and restore into a new file without
overwriting data or switching the running service. The local Linux amd64 image,
non-root operation and recovery/restart rehearsal passed. Actual-host, source-use,
human-review and public-release approval checks remain open.
The bounded local Docker preflight distinguishes a working Linux engine from an
installed client. The October 5-6 current-image rehearsal passed, including both
recent CelesTrak safeguards, offline notice collection, restart and recovery.
Public-mode rehearsal requires no DE440s kernel.
See [the repeatable rehearsal and recovery commands](docs/public-pilot.md).
Public source-use clearance is NOT complete: the review documents JPL publication
guidance, unresolved CelesTrak redistribution scope, owner-refresh policy gaps,
and legacy stellar provenance/notices. Missing Credits links are now present;
links alone are not permission. No provider has been contacted for permission.
SATCAT/OMM owner-refresh safeguards now include: non-200 responses, redirects and
ingestion failures stop this source until explicit terminal recovery, preserving
the last good cache. SATCAT first checks the small upstream directory, skipping
unchanged/older revisions without downloading the full CSV. These checks retain
the 12-hour minimum and preserve actual source/ingestion timestamps. The October 5
Docker image includes this change and the shared legacy-group guard; its complete
rehearsal finished October 6. Revalidate any changed release artifact.
Horizons/SBDB also share guarded, version-checked requests
and a bounded original-response cache. Remote JPL access requires a real operator
email in the private SSV_JPL_CONTACT environment setting; cached/local viewing
does not. Source-use clearance, legacy-source review and actual-host/human QA
remain open; these guards are not permission to publish or refresh production data.

The legacy owner satellite sample now shares the persistent CelesTrak guard too.
Its six groups are cached separately in SQLite for two hours across restarts and
both satellite endpoints; group order/count changes do not bypass that cache.
Ownership uses existing local SATCAT records without extra remote queries.
Public mode still disables this compatibility overlay. See the refresh-safety
guide above for terminal recovery and scientific/format limitations.

The existing backend viewer now supports stable object/lunar/catalog share links, UTC-preserving navigation, optional opt-in aggregate counts and a read-only public mode. Request budgets, security headers, owner-only backup/refresh commands and deployment packaging are included. It has **not been publicly deployed**. See [the launch, cost, privacy and maintenance runbook](docs/public-pilot.md) before exposing a server or buying hosting. Local owner mode remains the default.

The active viewer and catalog link to `/about` for an explanation, source credits
and a local-only bug-report exporter. No reporting address is configured; reports
are not sent. Plain-language status distinguishes calculated, cached and unavailable
positions. Tutorials and a broader UI redesign are deferred. See the
[current contributor and reporting guidance](CONTRIBUTING.md).

Vite is pinned to the patched 6.4.3 development release; the existing React renderer is unchanged. Use the documented pnpm lockfile rather than generating a separate npm lockfile.

Sol System Viewer is a browser-based scientific visualization prototype for heliocentric Solar System state vectors. The project is split into a Python FastAPI backend and a React + TypeScript + Three.js frontend so data-source logic stays on the server side and every rendered object carries explicit provenance.

## What the current prototype includes

- Interface language selection in the active backend viewer, catalog, About and
  the separate React viewer:
  English, Arabic (RTL), Simplified Chinese, French, Russian and Spanish. Planet
  names are searchable across languages; scientific IDs and private notes are
  unchanged. See [language scope, maintenance and tests](docs/interface-languages.md).
  Known source warnings now offer translated explanations plus verbatim originals.
  Native-speaker review packets are available; actual human review remains pending.
  Translations now load per language with cached/English fallback, not all at
  startup. See [measured loading costs and reproduction](docs/performance/startup-loading.md).

- Private lunar pins and bookmarks in the backend viewer/catalog: IndexedDB
  persistence, notes/tags, optional saved UTC, universal search and validated JSON
  backup import/export. Open **Saved places**. No account or cloud upload is
  required. Browser origins/ports have separate libraries; export before changing
  address. See [saved places, limits and verification](docs/private-saved-places.md).

- Public artificial-object catalog explorer at `/catalog`: persistent full SATCAT metadata, local search/filtering, on-demand OMM caching, and isolated Earth-centered SGP4 inspection. Unavailable positions remain absent. See [catalog sources, policies, limitations and validation](docs/data/public-artificial-catalog.md).

- FastAPI backend with validated Pydantic models.
- SQLite snapshot cache with source records, object records, state vectors, and sync history.
- Manual sync endpoint and sync-status endpoint.
- Deterministic UTC simulation clock with pause/resume, return-to-now, exact UTC selection, and 1x through 86,400x forward rates.
- Time-selected states through an injectable provider contract. The NASA/JPL 1800-2050 approximate model is the default. Validated local DE440s and bounded shadow comparisons require an explicit development switch; see [provider selection](docs/astronomy/provider-selection.md).
- React/Three.js clock integration that overlays those validated major-body states onto the wider catalog, displays actual provider/model/timescale metadata, and retains the last valid state when a refresh fails.
- React/Three.js provider-sampled major-body trajectories, including an explicitly Earth-relative Moon path, with camera-independent geometry and source warnings.
- JPL Horizons-derived heliocentric state-vector sync for the Sun, eight major planets, selected natural satellites, selected small bodies, and five outbound spacecraft.
- Sampled JPL Horizons orbit-trail endpoint.
- Derived main asteroid belt visual-guide endpoint and mini-viewer layer.
- JPL SBDB metadata endpoint for selected small bodies.
- Lower-precision CelesTrak GP/TLE satellite layer propagated with SGP4 into Earth-centered TEME coordinates, using a capped balanced sample from station, visual, weather, GPS-operations, geosynchronous, and science groups, enriched with official SATCAT ownership/source records.
- Satellite orbit tracks sampled from CelesTrak GP/TLE data with SGP4 for roughly one orbital period; group-specific colors distinguish the catalog subsets.
- First-pass Moon asset pipeline using NASA SVS CGI Moon Kit texture inputs and USGS/IAU Gazetteer labels.
- Backend-served `/assets` static route for runtime assets under `public/assets`.
- Lightweight backend-served viewer at `/` and `/viewer` for use before Node.js is installed.
- Object selection from map points, labels, the catalog list, or one unified navigation search.
- Hierarchical object grouping in the backend mini-viewer: Solar System -> planet -> planet system, plus separate stellar-system roots for future expansion.
- Metadata panel showing object name, type, source, epoch, frame, position vector, velocity vector, distance from Sun, distance from Earth, last synced timestamp, and lunar phase details when the Moon is selected.
- Clickable, screen-scaled velocity arrows derived from each synchronized state vector, with speed, unit direction, ecliptic direction angles, and heliocentric radial/tangential components in the motion panel. Zero and unavailable vectors are marked explicitly rather than invented.
- A Moon-only reference north marker showing projected ecliptic +Z, clearly distinguished from a physical rotational-pole solution.
- A toggleable 3D interstellar lattice with exactly 1 light-year spacing on X, Y, and Z.
- Toggleable Sun-centered wireframe distance shells at 0.1-light-year intervals, refining to a minimum interval of 0.01 light-year at deep zoom, with the 1.0-light-year shell emphasized.
- Validated composition profiles for every catalog object, separating confirmed, model-assisted, suspected, unknown, and not-applicable claims and carrying a distinct water/ice status plus official source.
- Click-selectable CelesTrak satellite markers and names with NORAD ID, SATCAT owner/source attribution, optional owner-country flag labels, propagation epoch, TEME vectors, speed, Earth-center distance, approximate WGS-72 altitude, orbital period when loaded, TLE lines, and precision caveats.
- True-distance rendering with exaggerated body dots and labels for readability; selected objects, stars, and planets draw above moons and small bodies so primary bodies remain readable from a distance.
- Symmetric turn-and-burn straight-line transit estimator with origin, destination, and midpoint peak-speed fields, including implied acceleration and explicit first-pass limitations.
- Static catalog-derived Alpha Centauri System placement in heliocentric ecliptic X-Y-Z coordinates as the first non-Solar-System root, including confirmed Alpha Centauri A, Alpha Centauri B, Proxima Centauri, Proxima Centauri b, and Proxima Centauri d objects.

## Data model

The backend syncs JPL Horizons vector ephemerides while preserving the validated fields needed by the viewer:

- `epoch_utc`
- `reference_frame`
- explicit time behavior: clock-driven model, cached snapshot, or cached parent-relative display offset
- `origin_body`
- explicit position units in kilometers
- explicit velocity units in kilometers per second when a source supplies velocity; unavailable values remain null
- source metadata and data-quality badge for every object
- composition confidence and principal components
- separate water/ice status, evidence caveat, and composition-source URL

Composition methodology and status meanings are documented in `docs/data/composition.md`. Simulation time, units, frames, fallback behavior, and DE440s setup are documented in `docs/astronomy/simulation-time.md` and `docs/astronomy/de440.md`. The bounded long-term sequence is in `docs/roadmap.md`.

The frontend behaves as a scientific client instead of a toy orbit animation: it reads validated backend state vectors and trajectories, shows source provenance for each object, and keeps renderer-only scaling separate from scientific coordinates.

## Repository layout

```text
sol-system-viewer/
  backend/
    app/
      services/
  frontend/
    src/
      api/
      components/
      types/
```

## Local setup

### Prerequisites

- Python 3.11+
- Node.js 24 for the React frontend and TypeScript/browser-clock tests (the version used for validation)
- pnpm 11+ for the locked frontend dependency graph

### Backend

```powershell
cd C:\path\to\sol-system-viewer\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The backend defaults to `http://localhost:8000` and stores its SQLite cache in `backend/sol_system_viewer.sqlite3` unless `SOL_SYSTEM_VIEWER_DB_PATH` is set.

These commands should be run in Windows PowerShell or a normal terminal, not in the Python IDLE shell. Calling the virtual environment's `python.exe` directly also avoids PowerShell's script activation policy.

For the simplest Windows path, you can also run `backend\setup-backend.bat` once and `backend\run-backend.bat` whenever you want to start the API.

The local launcher explicitly selects owner mode and binds to `127.0.0.1`.
It accepts an optional port: from this repository root, run
`& .\backend\run-backend.bat 8001` to use `http://127.0.0.1:8001/viewer`.
Keep the same hostname and port to keep using the same private pins/bookmarks.
If you previously set `SOL_SYSTEM_VIEWER_DB_PATH`, retain that value to use the
same server cache; otherwise the default cache above is used.

**Satellite checkbox disabled?** `python -m app.pilot_ops serve` starts the
restricted public preview, not the local owner viewer. It intentionally disables
the legacy satellite overlay and links to cached inspection at `/catalog`.
Use the local launcher for the overlay; do not remove public-mode safeguards.
Loading and failure messages now appear beside the satellite checkbox. The local
sample needs CelesTrak access when an eligible group cache is missing or older
than two hours; a restart alone no longer forces downloads. A blocked or failed
refresh reports an error rather than silently returning an expired group.
Unknown ownership stays blank when no matching local SATCAT record is available.
It is not an offline full catalog.

Satellite-control regression: `node scripts/satellite-controls.browser.mjs`
requires a local owner server on 8001, a public-preview server on 8002 and an
isolated Edge test profile with CDP on 9225. It tests real satellite loading,
ISS search/focus, visible source-failure recovery and public-mode restrictions.
Use a dedicated browser test profile, never your personal one.
An isolated fixture server can instead supply a test body using
`SSV_SATELLITE_TEST_NAME` / `SSV_SATELLITE_TEST_ID`; defaults remain ISS (ZARYA) / 25544.
The October 5 regression used a network-disabled Vallado fixture, not live ISS data.

### Frontend

```powershell
cd C:\path\to\sol-system-viewer\frontend
pnpm install
pnpm run dev
```

Open `http://localhost:5173` or `http://127.0.0.1:5173`. By default the frontend uses the same browser hostname with port 8000 for the API, so either local hostname works. Copy `.env.example` to `.env` and set `VITE_API_BASE_URL` only when the API runs elsewhere.

## Browser pages

- `http://127.0.0.1:8000/catalog` opens the public artificial-object catalog. Click **Sync catalog**, search/select a record, then **Load / refresh public orbit** for an eligible Earth-orbit object. Its UTC state is computed locally; missing elements never produce a made-up point.

- `http://127.0.0.1:8000/` opens the lightweight backend-served true-distance viewer.
- `http://127.0.0.1:8000/viewer` opens the same viewer directly.
- `http://127.0.0.1:8000/docs` opens Swagger API documentation.
- `http://127.0.0.1:5173/` opens the React/Three.js client while `pnpm run dev` is running.

React/Three.js controls:

- Search at the top of the page for catalog bodies, adopted USGS/IAU lunar features, or loaded Earth satellites. Type a prefix such as `Ear`, or a name such as `Mare Tranquillitatis` or `ISS`. Arrow keys choose a result, Enter focuses it, and Escape closes the dropdown; clicking a result works too.
- Selecting a search result moves the camera. Ordinary object-list selection only changes the selection. Reset view exits focused inspection.
- Lunar feature search includes small named sites outside the ordinary label filter. A separate gold ring marks the chosen Gazetteer center even when Moon labels are hidden.
- Earth satellite search loads a capped sample through the backend on first use. Selecting one opens a separate Earth-centered TEME inspection at the record's epoch; its metadata shows source, owner, position and speed. This inspection does not follow the Solar System clock.
- Missing lunar assets or an unavailable satellite source produce a status message and Retry search data button; catalog body search stays available.
- Use Pause/Resume, Return to now, the 1x through 86,400x rate selector, or Set UTC. Exact date/time input is deliberately interpreted as UTC.
- Major-body states refresh once per wall-clock second while running. A failed refresh leaves the last valid state visible and shows a warning.
- Return to now and Set UTC resample major-body trajectories around the requested epoch. Ordinary clock ticks move the body markers without rebuilding every path.
- Use Focus selected to move the camera target to a selected catalog body, or Reset view to restore the ecliptic top-down view.
- The provider badge reports the source actually returned by the API, such as `DE440s | offline` or `Approximate JPL model | offline`.
- Body sizes are exaggerated. Position distances remain proportional at 15,000,000 kilometers per Three.js scene unit.

Backend mini-viewer controls:

- Read the exact current simulation timestamp under `Simulation time (UTC)`.
- Use `Pause`/`Resume`, `Return to now`, the rate selector, or `Set UTC`. The date field is always interpreted as UTC, never as browser-local time.
- Default clock states cover the Sun and eight approximate planet solutions; Moon remains on its stated cached/display behavior. Explicit development DE440s selection updates only the configured supported physical centers. Actual provider badges and fallback disclosures remain data-driven.
- Left-drag the map to pan.
- Right-click drag to orbit a full 360 degrees around the selected body or loaded artificial satellite without recentering it. Horizontal movement controls yaw, unrestricted vertical movement crosses both poles, and Shift + horizontal movement controls roll.
- Press Space outside a form control to select the Sun without recentering or changing the current zoom.
- With the Moon selected, use the arrow keys to traverse the lunar surface view. Hold Shift for larger steps.
- Use the mouse wheel to zoom deeply at the cursor for Moon and future planet inspection. Lunar feature labels remain visible during mouse panning, rotation, and wheel zoom.
- Click any natural-body dot or name to select it without moving it to the center.
- With the CelesTrak layer enabled, click an artificial-satellite marker or displayed name to select it. Double-click or use `Zoom selected` for a deeper Earth-orbit view.
- Select an object from the foldered Sol-system object list.
- Use `Find and navigate` to search all catalog bodies and all adopted USGS/IAU lunar feature names. Results are ranked by exact, prefix, word-prefix, and descriptive matches; choosing a result selects it, pans it into view, and zooms appropriately. The loaded CelesTrak sample joins the same results after the first two-character search. The collapsible tree remains organized as `Solar System -> Earth -> Earth System -> Earth, Moon`, with equivalent planet-system subsets and a separate `Alpha Centauri System` root containing `Alpha Centauri AB System` and `Proxima Centauri System` subsets.
- Sort the object list by default order, alphabetized order, or a persisted custom drag order.
- Double-click an object, press `Zoom selected`, or use an object row's `Zoom` control to zoom toward it without recentering selection.
- Toggle the 1-light-year 3D interstellar grid. It appears at interstellar scale; each interval is 9,460,730,472,580.8 km.
- Toggle Sun-centered light-year shell spheres. Normal spacing is 0.1 ly; deep zoom refines to 0.01 ly and never below it. The 1.0 ly shell is a heavier gold wireframe. Because 0.01 ly is about 632.41 AU, this layer appears at wide Solar-System and interstellar scales rather than in close planetary views.
- Toggle velocity arrows and click an arrow, depth symbol, `v=0`, or `v?` marker to inspect motion data.
- Toggle the Moon reference north marker. `N` means ecliptic +Z, not the Moon's measured rotational pole.
- Toggle the Moon surface texture layer.
- Toggle official USGS/IAU Moon labels, filtered by zoom; closer zoom reveals smaller official features.
- Toggle the derived main asteroid belt guide between Mars and Jupiter.
- Toggle the lower-precision balanced CelesTrak satellite layer. The default request caps positions at 144 satellites and orbit tracks at 72 objects to keep camera interaction responsive.
- Toggle SATCAT owner-country flags after satellite names. The detail pane always shows the owner/source record; international organizations and historical regions are not assigned a false national flag.
- Satellite colors are categorical UI colors: cyan stations, gold visual, blue weather, green GPS operations, pink geosynchronous, and lavender science. The same color is used for a satellite and its orbit track. Color does not encode owner, health, precision, altitude, or physical composition.
- Toggle satellite orbit tracks. These are 3D orbital trajectories/orbit tracks; a surface projection would be called a ground track.
- Use `Reset camera` to return to the top-down view.
- Use the turn-and-burn transit estimator to estimate a rest-to-rest, current straight-line trip. Entered speed is peak midpoint speed in km/s; the model accelerates over half the distance, flips, and brakes over the second half.
- Use Manual sync to refresh the high-precision JPL Horizons snapshot catalog. This is separate from the local clock model and remains available as fallback data.

## API surface

- `GET /api/objects`
- `GET /api/simulation/state?at_utc=2026-08-28T16%3A00%3A00Z` for model-supported time-selected states with selected/actual provider, model, precision, UTC/TT/TDB epochs, origin, frame, units, target definitions, fallback reason, and limitations; default is approximate, not DE440s
- `GET /api/objects/{id}` where current object IDs include the Sun, eight major planets, selected natural satellites, selected small bodies including Ceres, Pallas, Vesta, Bennu, Ryugu, Apophis, and Eros, outbound spacecraft `voyager_1`, `voyager_2`, `pioneer_10`, `pioneer_11`, and `new_horizons`, plus Alpha Centauri IDs such as `alpha_centauri_system`, `alpha_centauri_a`, `alpha_centauri_b`, `proxima_centauri`, `proxima_centauri_b`, and `proxima_centauri_d`
- `GET /api/orbits?objects=earth,moon,mars&at_utc=2025-01-01T00%3A00%3A00Z` for clock-centered trajectory samples with explicit provider, model, origin, frame, units, timescale, window, limitations, and partial-failure warnings
- `GET /api/asteroid-belt`
- `GET /api/small-bodies`
- `GET /api/satellites`
- `GET /api/satellites/orbit-tracks`
- `POST /api/sync`
- `GET /api/sync/status`
- `GET /api/health`
- `GET /health` (simple liveness alias)
- `GET /api/health`
- Static runtime assets under `/assets/...`, including `/assets/moon/labels/moon_iau_features.geojson` when prepared

## Moon asset workflow

Moon assets are documented in `docs/assets/moon-assets.md`.

Runtime locations:

- `public/assets/moon/textures/moon_color_8k.webp`
- `public/assets/moon/labels/moon_iau_features.geojson`
- `public/assets/moon/source/` for local-only raw downloads

Prepare assets from the repository root after manually downloading the official files:

```powershell
node scripts/prepare-moon-assets.js
```

The script has no npm dependencies. It parses the USGS/IAU Moon center-point shapefile into GeoJSON and optionally uses ImageMagick `magick` to convert the NASA SVS 8K TIFF into WebP. If the texture has not been generated, both viewers use fallback Moon materials and continue running. If labels are missing, label layers remain hidden without crashing. Deep zoom is enabled so generated Moon textures and future planet textures can be inspected much closer than the system-scale overview. The backend viewer renders the spherical texture with a cached WebGL fragment shader; the previous JavaScript pixel renderer remains available only as a compatibility fallback.

Orientation caveat: this first pass assumes a spherical Moon, planetocentric latitude, and east-positive longitude. NASA SVS maps are equirectangular and centered on 0 degrees longitude; if labels are mirrored or shifted after texture generation, inspect the lunar coordinate orientation options before editing source data.

## Astronomy-specific implementation notes

- State vectors are heliocentric and use kilometers plus kilometers per second internally.
- Clock-driven states pass through `backend/app/services/ephemeris_provider.py`. The default is NASA/JPL Table 1 mean elements for 1800-2050. Explicit development-only DE440s selection has atomic approximate fallback; shadow mode never changes returned positions.
- DE440s requests are converted from user-facing UTC to TDB with Skyfield's bundled tables. The kernel's barycentric ICRF states are made heliocentric by subtracting the simultaneous Sun state, then rotated into J2000 ecliptic coordinates. Positions use kilometers and velocities use kilometers per second.
- DE440s returns separate Earth-geocenter and Moon-center states. Its compact file supplies only system barycenters for Mars through Neptune; requesting any of those physical centers causes whole-snapshot approximate fallback. The approximate default/fallback retains its explicit Earth-Moon-barycenter compatibility limitation. See the development-only target-subset examples in the provider-selection guide.
- The backend requests JPL Horizons `EPHEM_TYPE=VECTORS`, `CENTER=500@10`, `REF_PLANE=ECLIPTIC`, `REF_SYSTEM=ICRF`, `OUT_UNITS=KM-S`, and `VEC_TABLE=2`.
- Major-body orbit trails are ephemeris-sampled trajectories from the active provider at the selected UTC. The Moon trail is explicitly Earth-geocentric; selected natural satellites, small bodies, and spacecraft retain separate JPL Horizons trails. They are not circular animations. See `docs/astronomy/trajectories.md`.
- Static orbit guide rings are distance guides based on current heliocentric distance and are visually subordinate to sampled trails. Distant stellar-system objects are excluded so fixed exoplanet markers do not acquire false Sun-centered rings.
- The asteroid belt layer is a derived annular visual guide, not a live asteroid catalog. It is drawn separately from the JPL Horizons state-vector objects.
- The visible body dots are exaggerated so objects can be clicked and inspected.
- Composition records are static, validated backend metadata separate from the ephemeris cache. Each record includes principal materials, confidence, water/ice status, evidence caveat, and an official NASA/JPL source URL. Unknown composition is reported explicitly rather than inferred.
- The light-year shell layer uses three orthogonal great circles per radius so it remains a sphere under pitch, yaw, and roll. It renders every requested interval when distinguishable, but decimates subpixel-coincident shells in very wide interstellar/outbound views to protect camera responsiveness. The minimum interval is 0.01 ly, or 94,607,304,725.808 km.
- Satellite ownership uses the official CelesTrak SATCAT `OWNER` field and owner/source-code table. Country records receive Unicode flag sequences; joint programs can receive multiple flags; organizations, historical regions, and unknown values receive no fabricated nationality. The full method is documented in `docs/data/satellite-ownership.md`.
- Artificial-satellite altitude is an approximate display value formed by subtracting the SGP4 WGS-72 equatorial radius of 6,378.135 km from the TEME position magnitude. It is not terrain-relative geodetic altitude.
- Moon labels and lunar search records are sourced from adopted USGS/IAU Gazetteer GIS entries; no invented or unofficial names are used. The roughly 9,000-name search index is normalized once when GeoJSON loads rather than reprocessing every record on each keystroke.
- The backend mini-viewer renders the Moon texture as a spherical equirectangular projection so camera yaw/pitch/roll changes the visible lunar face instead of showing a static flat image.
- The primary Moon renderer is a persistent 64-by-32 indexed WebGL sphere between separate scene and full-resolution annotation canvases. It samples a 4096-by-2048 in-memory derivative of the NASA-derived 8K runtime source, then releases the decoded 8K image and CPU staging surface after successful GPU upload. Its drawing buffer remains at a stable CSS-pixel resolution while moving, avoiding expensive GPU/compositor surface reallocations; camera orientation changes are passed directly to the sphere shader.
- Camera trigonometry, lunar label geometry, artificial-satellite world geometry, JPL trail coordinates, and asteroid-belt coordinates are cached. During ordinary left-drag panning, satellite and planetary trails are temporarily decimated and expensive marker shadows are disabled; right-drag rotation retains every trajectory vertex so tilted paths remain curved. Full samples and styling return on release. Deep Moon inspection omits system-scale shells, trails, links, asteroid particles, and artificial-satellite layers that are outside the useful lunar view; those layers return automatically on zoom-out or selection change. Detailed policy: `docs/performance/rendering.md`.
- Official lunar feature records are normalized, filtered, and diameter-sorted once when GeoJSON loads. Labels remain a separate 2D overlay and are culled outside the viewport. Deep-zoom Moon compositing also crops the cached sphere bitmap to the visible viewport before scaling. Labels stay visible during panning, rotation, keyboard traversal, and wheel zoom.
- If WebGL initialization, texture upload, or rendering fails, the backend viewer automatically falls back to the earlier CPU sphere renderer.
- Moon texture loading uses only the documented NASA SVS CGI Moon Kit runtime derivative.
- The Moon and selected natural satellites remain part of the heliocentric snapshot. The backend mini-viewer draws subtle parent-body links for natural satellites when zoomed or selected.
- Natural satellites and the five outbound spacecraft are JPL Horizons heliocentric state-vector objects. CelesTrak artificial satellite positions and orbit tracks remain lower-precision Earth-centered TEME overlays from GP/TLE plus SGP4, not JPL planetary ephemerides.
- Voyager 1, Voyager 2, Pioneer 10, Pioneer 11, and New Horizons use official JPL Horizons spacecraft command IDs. Their trajectories are excluded from default Solar-System auto-scaling unless selected, preventing distant probes from compressing the planetary view.
- The CelesTrak layer interleaves unique NORAD catalog IDs across six official groups and caches downloaded TLE sets for 15 minutes. API callers can choose a supported subset with the comma-separated `groups` parameter.
- In this app, satellite path lines are called orbit tracks or orbital trajectories. Ground track is reserved for a path projected onto Earth's surface.
- The 3D interstellar grid uses the IAU 2012 exact astronomical unit and a light-year defined as light travel over one Julian year (365.25 days): 9,460,730,472,580.8 km. It is hidden automatically below interstellar scale because a physically correct 1-ly cell lies far outside a Solar-System view.
- Velocity arrows are projections of instantaneous state vectors at their listed epochs. Circled dot/cross symbols indicate motion nearly toward/away from the camera. `v=0` means zero in the stated frame; `v?` means no velocity was supplied.
- The Moon-only north marker represents ecliptic coordinate north (+Z). It is a reference-frame marker, not an IAU body-specific spin-pole model.
- The Alpha Centauri objects are static, catalog-derived markers, not JPL Horizons ephemeris bodies. Alpha Centauri A/B and Proxima Centauri are converted from CDS SIMBAD catalog values into the viewer's heliocentric ecliptic frame. Proxima Centauri b/d are confirmed by NASA Exoplanet Archive and are drawn as fixed semi-major-axis offsets from Proxima until a proper exoplanet orbital phase model exists.
- The mock provider remains in the source tree only as a development fallback reference.

## Milestones

### Milestone 1

Complete: repo structure, FastAPI backend, SQLite cache, React/TypeScript scaffold, backend mini-viewer, object click panels, sync status, and true-distance scale.

### Milestone 2

Complete: JPL Horizons-derived state vectors for the Sun, eight major planets, selected natural satellites, selected small bodies, and selected outbound spacecraft, with SQLite caching and source badges.

### Milestone 3

Complete in the backend mini-viewer: sampled orbital trails, Moon/Earth inspection aid, natural-satellite parent links, object search, foldered object list, object-list sorting, custom drag ordering, turn-and-burn transit estimates, computed lunar phase details, first-pass official Moon labels, and safe Moon texture fallback behavior.

### Milestone 4

Prototype implemented: expanded selected asteroid set, JPL SBDB metadata, five JPL Horizons outbound spacecraft, and a balanced CelesTrak GP/TLE plus SGP4 satellite layer. The artificial-satellite layer is explicitly lower precision and should later receive proper frame transformation before being treated as anything beyond an approximate visualization overlay.

## Validation

From the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
node --test scripts\simulation-clock.test.mjs scripts\viewport-paths.test.mjs scripts\viewer-viewport.test.mjs
cd frontend
pnpm install
pnpm run test
pnpm run build
```

There is currently no configured formatter or linter command. The production build performs strict TypeScript checking before Vite bundling. The current build succeeds and reports a non-fatal warning that the existing main JavaScript chunk is larger than 500 kB.

Earth close-up rendering now clips dashed guide rings before Canvas rasterization,
avoiding large offscreen dash workloads without changing the Moon renderer or
scientific paths. See [rendering performance and the reproducible browser probe](docs/performance/rendering.md).

The backend viewer keeps the map first on compact displays, with Map / Controls /
Selection navigation. Moving between monitors or changing browser size preserves
the current view and refreshes canvas pixel density. See [HDMI, scaling and tested
aspect ratios](docs/display-compatibility.md).

## Current bounded milestone

Complete: the React/Three.js client now uses the same deterministic clock, `/api/simulation/state`, and `/api/orbits` contracts as the backend viewer. It merges live scientific states without discarding catalog metadata, renders an Earth-relative Moon trajectory correctly, displays active-provider provenance, aborts stale requests, and preserves the last successful state/path on failure.

Universal navigation search is also complete in React. It reuses the shared ranking module, indexes the committed USGS/IAU lunar records once, and focuses bodies, lunar features, and loaded satellites. See `docs/architecture/react-search.md` for coordinate assumptions, browser test commands, and limitations.

The next bounded milestone is to add sampled satellite orbit tracks to the Earth-centered inspection view.
