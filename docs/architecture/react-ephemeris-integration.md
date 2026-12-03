# React ephemeris integration

## Purpose

The React/Three.js client is a view over backend-owned astronomy. It does not calculate planetary orbits, query Horizons, open an SPK kernel, or convert UTC into TDB. It asks the internal API for a validated state and renders that response.

## Data flow

1. `useSimulationClock` wraps the same tested `public/assets/js/simulation-clock.mjs` module used by the backend-served viewer.
2. `App` requests `/api/objects` for durable catalog metadata and `/api/simulation/state` for the selected UTC.
3. `mergeCatalogWithSimulationState` replaces source, quality, and state-vector fields only for matching clock-driven object IDs. Radius, color, composition, sort order, and cached-sync metadata remain catalog-owned.
4. `SystemViewer` converts validated kilometers to renderer units and performs the ecliptic-to-Three.js axis remap at the rendering boundary.
5. `/api/orbits` supplies sampled trajectories. Sun-centered trails remain at the scene origin. The Moon trail carries `origin_object_id: earth`, so its relative points are translated by Earth's current clock-driven position.

## Refresh policy

- The displayed clock updates four times per second for readable controls.
- While running, major-body state is requested at most once per wall-clock second.
- A new state request aborts the previous browser request, preventing an older response from replacing a newer timestamp.
- Trajectories load at startup and are resampled only for explicit Set UTC, Return to now, or manual-sync actions.
- Failed state or trajectory refreshes preserve the most recent successful result and display a warning.

This policy keeps the body marker current without sampling nine complete trajectories every second.

## Renderer lifecycle and Moon performance

Three.js resources have separate update paths:

- Body appearance changes rebuild body geometry.
- Clock changes update existing `Object3D.position` values in place.
- Trajectory responses rebuild only the trajectory group.
- Selection changes rebuild only the small selection highlight and trajectory material emphasis.

The separation is important for the Moon. A clock tick does not recreate its sphere, reload its 8K texture, or regenerate its possible label sprites. Camera orbit and pan change camera matrices while trajectory vertex buffers remain unchanged, so tilted paths cannot collapse into camera-derived straight segments.

## Scale and coordinate disclosure

- Scientific API positions: heliocentric `ECLIPJ2000`, kilometers.
- React display scale: 15,000,000 kilometers per scene unit.
- Renderer axes: scientific `(X, Y, Z)` becomes Three.js `(X, Z, Y)`.
- Body radii: deliberately exaggerated for visibility and not on the distance scale.
- Moon trajectory: Earth-relative samples translated to Earth's current displayed position.

## Fallback behavior

The badge is generated from the returned API metadata, not from a frontend assumption. A local DE440s response displays `DE440s | offline`. If the provider chain returns the approximate model, the badge displays `Approximate JPL model | offline`, and the API fallback reason remains visible.
