# Display sizes, HDMI and browser scaling

The active product is the Python-served viewer at `/viewer`. This describes that
viewer, not the separate React application.

## Layout

Above 1,100 CSS pixels, the existing three-column layout remains: controls, map,
selection. At or below that width, the map now appears first, followed by independently
scrolling controls and selection. The sticky Map / Controls / Selection buttons
move between these sections without changing saved-place URL fragments.

The map has an explicit, nonzero height. Its coordinate/provenance caption is
bounded to the map rather than the full browser width and can scroll if necessary.
All caption text remains available. Navigation labels use the existing six-language
system; the new translations still await human review.

Windows display scaling and browser zoom can reduce the browser's logical (CSS)
width even when a TV reports a larger physical resolution. Previously the compact
layout put a 100vh control panel before the map, hiding the map below the first
screenful. For example, a 1024 x 576 browser viewport put the map's top at y=576.
The map-first layout removes this failure.

## Preserve the view when changing displays

Previously a resolution change rescaled projected world coordinates without
rescaling the camera's pixel pan. A close-up could therefore appear empty because
its selected object moved far outside the new viewport.

`public/assets/js/viewer-viewport.mjs` centralizes the existing projection scale.
Resizing proportionally adjusts pixel pan offsets to keep the same world location
at the center of the viewport. This is not an automatic selection-focus action:
manually panned, off-center views remain off-center. Zoom, orientation, selection,
simulation time and scientific coordinates are unchanged.

The viewer watches container size, window resize and display-density changes.
An inexpensive comparison in the existing 250 ms UI tick covers environments that
change density without emitting an event. Canvas buffers resize only when their
dimensions change. Canvas2D density retains its existing maximum of 2; the Moon
WebGL layer retains CSS-pixel resolution and its stable-buffer rendering policy.

## Checked on 2026-09-11 and 2026-09-13

The repeatable Edge browser test covers 20 transitions:

- 640 x 480, 800 x 600 and 1024 x 768 (4:3).
- 1280 x 720, 1366 x 768, 1920 x 1080 and 3840 x 2160.
- 1024 x 576 at 1.25x density (a scaled 720p-sized viewport).
- 1920 x 1080 at both 1x and 2x density, including density-only changes.
- Both sides of the compact breakpoint: 1100 and 1101 pixels.
- 480 x 270, 320 x 568, 390 x 844, 844 x 390 and 1080 x 1920.
- 2560 x 1080 and 3440 x 1440 ultrawide.

Assertions check actual map bounds and pixels, selected-Earth position after
resize, preservation of manual panning, fixed paused UTC, correct backing-buffer
resolution, horizontal overflow, compact navigation, independent panel scrolling,
all six languages and lunar surface rendering.

```powershell
# From the repository root:
node --test scripts/viewer-viewport.test.mjs
# Requires owner viewer on :8001 and a dedicated Edge CDP test profile on :9225:
node scripts/viewer-layout.browser.mjs
```

The browser test must use an isolated profile, not personal browser storage.
It saves screenshots and measured bounds beneath ignored
`frontend/node_modules/.cache/aspect-ratio/`.

Final resumed verification on 2026-09-13: 88 Python, 64 shared JavaScript and
9 React tests passed (161 total). TypeScript and the production build passed;
the existing large React chunk warning remains. The layout, language,
saved-places, satellite-controls and Earth-rendering browser suites all passed.
/health and /viewer returned HTTP 200.

The layout test now waits for shared-link camera focus, not merely the earlier
cached-Earth render. This fixes a cold-start test race without relaxing the
resize, position, density or visible-pixel assertions.

These are browser viewport/density tests, not tests on the owner's physical Sony
TV. HDMI overscan, driver faults, cable problems and device-specific compositing
failures cannot be certified by emulation. A TV's obsolete built-in browser is
also a different compatibility target; viewing the computer over HDMI uses the
computer's browser and does not require publishing SSV on the network.
