# Universal search in React

The React page at http://127.0.0.1:5173 now uses the same name-ranking module as the backend page at /viewer. These remain separate interfaces. No backend astronomy algorithms were changed in this slice.

## Using search

Type `Ear`, `Mare Tranquillitatis`, `Statio Tranquillitatis`, `Moon`, `Neptune`, `ISS`, or a satellite catalog number in the top search box. Exact and prefix matches rank first; objects win ties over lunar features and satellites. Results include their category. Up/down arrows change the active result, Enter selects it, Escape closes the dropdown, and pointer selection is supported.

Search moves the camera to the result. Ordinary catalog selection changes the highlight and detail panel without centering. Reset view restores the Solar System scene and clears focused inspection. Focused Solar System bodies follow subsequent clock position updates by applying the body's translation to the camera, so the selected Moon does not immediately drift out of a close view.

## Sources and loading

- Catalog bodies: existing /api/objects metadata and /api/simulation/state positions.
- Lunar names: existing public/assets/moon/labels/moon_iau_features.geojson. Only records explicitly marked `Adopted by IAU`, with a nonempty name and finite latitude/longitude, enter search. The data is loaded once and shared with the Moon renderer. The existing NASA SVS texture remains the only surface texture.
- Artificial satellites: /api/satellites?limit=144, fetched on first search focus. The backend owns CelesTrak retrieval and propagation. Satellite names, IDs, and owners are searchable. Search covers the loaded sample, not every satellite in existence.

Lunar and satellite failures are independent of catalog loading. The status line reports unavailable data and exposes Retry search data. A 30-second satellite request timeout prevents an indefinitely pending search source. Repeated keystrokes do not make repeated external requests.

## Lunar focus and rendering

The camera faces the Gazetteer coordinate on the spherical Moon. Latitude is planetocentric in [-90, 90] degrees and longitude is east-positive, accepting [-180, 360] degrees and wrapping at the seam. The camera framing accounts for viewport aspect ratio and feature diameter, with a lower zoom bound appropriate to the existing untiled texture and spherical geometry.

The gold ring is a selection marker at the feature center; its diameter does not represent the feature's physical boundary. It is independent of the ordinary label toggle and the large-feature filter. Small sites such as Statio Tranquillitatis remain searchable. Other enlarged bodies are hidden during lunar feature inspection to prevent the exaggerated Earth mesh from covering the Moon. Ordinary body search temporarily suppresses overlapping enlarged markers for the same reason.

Three.js SphereGeometry places u=0.5 at +X. The existing lunar label convention places zero longitude at +Z. Rotating the textured sphere by -90 degrees around its local Y axis aligns these conventions. The longitude-to-U helper also now places zero longitude at u=0.5. This is texture registration on a spherical model, not a new physical lunar rotation or libration solution.

Lunar label sprites are approximately 18 pixels high instead of using fixed world-unit sizes, which previously made them cover the screen at deep zoom. Back-facing labels are hidden. Label membership is cached at the existing zoom thresholds. Search indexing does not run during camera animation or clock ticks; selecting a feature adds one ring and reuses the existing Moon geometry and texture. Texture completion after material disposal is safely discarded.

## Satellite inspection

Artificial satellite vectors are Earth-centered TEME snapshots, whereas planetary positions are heliocentric ecliptic J2000 vectors. Search therefore opens a separate local satellite inspection. No unimplemented TEME-to-ecliptic conversion is implied.

The inspection shows Earth at the origin using the catalog radius, at 1,000 km per scene unit, with an enlarged satellite marker at its provided TEME vector. The display axis swap `(X,Y,Z) -> (X,Z,Y)` is the same renderer-only convention used elsewhere; it does not change the frame label. The record's propagation epoch, source, owner, position in km, speed in km/s, and lower-precision badge are visible. Changing the planetary clock does not repropagate the satellite. Search for another body or Reset view returns to the Solar System scene.

This slice does not add satellite orbit tracks, continuous SGP4 propagation in React, physical satellite sizes, terrain displacement, or a new astronomical orientation model.

## Checks

From the project root:

```powershell
node --test scripts\simulation-clock.test.mjs scripts\universal-search.test.mjs scripts\lunar-navigation.test.mjs
cd frontend
pnpm run test
pnpm run build
```

The focused tests cover catalog/official-feature/satellite matching, missing and malformed lunar data, small named sites, near-side/far-side/polar camera focus, portrait framing, and the sphere's texture registration.

For the repeatable browser test, start backend and frontend, then start an isolated installed Edge browser from the project root:

```powershell
$profile = Join-Path (Get-Location) 'frontend\node_modules\.cache\search-browser'
New-Item -ItemType Directory -Force -Path $profile | Out-Null
Start-Process -FilePath 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe' -WindowStyle Hidden -ArgumentList @('--headless=new', '--no-first-run', '--remote-debugging-port=9225', '--remote-debugging-address=127.0.0.1', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', "--user-data-dir=$profile", 'about:blank')
node scripts\react-search.browser.mjs
```

This local test exercises keyboard and pointer selection, real lunar assets, live satellite lookup, pause, reset, missing-asset/source failures and retry, and mobile overflow. Screenshots go into the ignored frontend/node_modules/.cache/search-verification directory. Satellite success checks require the backend's cache or CelesTrak availability. The test creates and closes its own tab; use only the isolated browser above, never a personal debugging session.
