# Rendering performance policy

## Shared camera transform

The 2D scientific viewer projects all three-dimensional layers through the same pitch, yaw, and roll transform. The sine and cosine values for that transform are cached by camera orientation and reused by bodies, orbital trails, lunar labels, velocity arrows, north markers, and artificial-satellite tracks. Before this cache existed, each projected vertex recalculated the same six trigonometric values.

## Moon

The committed runtime texture remains the NASA-derived 8K asset. The browser prepares a 4096 by 2048 sampling surface before uploading the texture to WebGL. After a successful upload, it releases both the decoded 8K source image and the CPU staging surface, removing approximately 160 MB of unnecessary CPU-side image memory while retaining the approximately 32 MB base GPU texture. The staging resources remain available only when the WebGL upload fails and the CPU compatibility renderer needs them.

The renderer uses three ordered canvases: the scientific scene, the transparent WebGL Moon, and full-resolution scientific annotations. This avoids both the former GPU-to-2D bitmap transfer and the full-scene destination-out erase. The Moon is a 64-by-32 indexed spherical mesh, so longitude/latitude mapping and camera rotation are evaluated per vertex rather than reconstructed per pixel. A scissor rectangle limits fragment work to the visible Moon bounds.

The Moon layer follows CSS-pixel resolution and keeps that drawing-buffer size stable across pointer interaction. Resizing a WebGL drawing buffer reallocates the browser's GPU/compositor surface, so interaction no longer switches between half and full resolution. Camera angles are sent directly to the sphere shader without drag-time quantization. GPU mipmaps keep the 4096-by-2048 texture efficient at distant zoom levels.

Official lunar labels remain on the independent full-resolution annotation layer. During pointer movement the renderer caps text to the 48 highest-priority visible names and retains a point marker at each displayed feature; releasing the pointer restores the complete zoom-dependent label budget. This avoids repeatedly rasterizing as many as 220 outlined text strings per frame while preserving orientation landmarks.

Official USGS/IAU labels remain visible during interaction. Their spherical surface normals are calculated once when the Gazetteer data loads. Screen-relative label geometry is cached by radius and camera orientation, so ordinary panning only offsets the cached positions.

When the Moon is selected beyond the deep-inspection threshold, system-scale light-year layers, orbit trails, asteroid particles, natural-satellite links, and artificial-satellite layers are skipped. These layers are normally outside the lunar surface viewport but still consume projection and raster work. They return automatically when the camera zooms out or the selection changes.

If WebGL fails, the CPU fallback remains available. It uses a bounded image surface because per-pixel spherical reprojection in JavaScript is substantially more expensive than the shader path.

## Artificial satellites

Satellite positions and complete orbit tracks remain present in memory and retain their original CelesTrak TLE/SGP4 provenance.

Earth-relative positions are converted from kilometers to viewer astronomical units once after data loads, not once per frame. Orbit-track paths are batched by their existing category color. During ordinary left-drag panning the renderer draws every third sampled track vertex and disables marker glow shadows. Right-drag rotation retains every trajectory vertex because sparse samples become visibly straight chords when an orbit is tilted. Pointer release restores every track sample and all marker glow styling.

Satellite names, flags, selection hit areas, and detail records remain available during interaction. Text widths are cached until the satellite set or flag-label toggle changes.

## General culling

Static JPL orbit-trail and asteroid-belt coordinates are converted once after loading. Radial layers wholly outside the viewport are skipped conservatively. Offscreen body labels and velocity arrows are not sent to the canvas renderer, but their source objects remain in the catalog and become visible again when the camera returns. The reference north marker is now Moon-only.

These optimizations change temporary rendering density while the camera is moving. They do not change state vectors, reference frames, epochs, object metadata, selected-object behavior, or the full-quality resting scene.

## Earth close-up: dashed-path rasterization

An Earth close-up could remain slow with no satellites loaded. The Moon texture
was resident, but Earth selection kept the Moon at a six-pixel marker: no lunar
surface draw was submitted. Disabling the texture did not remove the slowdown.

The dominant cost was Canvas2D expanding dashed, Sun-centered distance-guide
rings with very large offscreen extents. JavaScript path submission looked fast,
but the deferred rasterization could take hundreds of milliseconds. Checking
only whether a ring's bounding disc intersected the viewport did not exclude
rings that surrounded the view without any visible circumference.

`public/assets/js/viewport-paths.mjs` now clips dashed polylines to the viewport
with a small antialiasing margin, before submitting them to Canvas. Disconnected
visible runs stay disconnected; cumulative original path length preserves dash
phase after each offscreen section. Original scientific coordinates, trajectory
sampling, Moon mesh/texture/labels and camera transforms are unchanged. Solid
ephemeris paths retain their existing rendering path.

Controlled local comparison on 2026-09-11: isolated headless Edge, 1440 x 1000
viewport, Earth selected, no loaded satellites, eight rotated draws per case.
Each sample includes a one-pixel Canvas readback to force pending rasterization.
This is a draw-cost probe, **not a foreground FPS or compositor benchmark**.

| Internal camera zoom | Pitch | Before mean | After mean |
| --- | --- | --- | --- |
| 3,000 | 0 degrees | 130.5 ms | 3.1 ms |
| 10,000 | 0 degrees | 318.9 ms | 1.3 ms |
| 10,000 | 45 degrees | 268.7 ms | 1.5 ms |
| 100,000 | 45 degrees | 544.4 ms | 1.3 ms |

The first post-change case includes warm-up. Hardware, GPU/compositor scheduling,
viewport and source geometry affect results; no universal FPS claim is implied.

Run from the repository root:

```powershell
node --test scripts/viewport-paths.test.mjs
# Requires the local owner viewer on :8001 and a dedicated Edge CDP test profile on :9225.
node scripts/earth-rendering.browser.mjs
```

The browser probe instruments only its intercepted copy of the page, never the
production viewer, and writes ignored results under
`frontend/node_modules/.cache/earth-rendering/latest.json`.
It asserts that Earth-only draws do not invoke the lunar surface renderer and
compares clipped paths against real Canvas raster output for crossing segments,
odd dash patterns, re-entry and an ellipse. Unit tests cover offscreen rejection,
geometry continuity, invalid inputs and non-mutation. Do not use a personal
browser profile for these checks.

## Verification notes

Automated browser checks must distinguish command execution from presentation scheduling. An earlier half-resolution interaction build completed a synchronized full scene draw in 0.5 to 1.4 ms, averaging 0.85 ms across 16 rotated lunar frames, but resizing the WebGL drawing buffer at pointer boundaries was removed because that timing omitted compositor-surface reallocation. Headless and hidden Edge windows also presented changing WebGL canvases at roughly 2 frames per second because those surfaces are background-throttled. That background presentation rate is not used as a foreground renderer benchmark.

The artificial-satellite interaction benchmark reached the test display ceiling of approximately 120 frames per second with 144 satellite markers and 72 complete orbit tracks loaded. Final foreground perceived performance still depends on browser graphics acceleration, display refresh rate, viewport size, and local GPU drivers.
