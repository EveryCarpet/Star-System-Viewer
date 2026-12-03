# Translation loading benchmark

Measured 2026-09-15. Active product: /viewer on local owner port 8001.
Comparison client: the production React build served by Vite preview on port 5173,
with its ordinary owner-mode backend on 8000. No renderer or astronomy change.

## Decision

Keep the on-demand loader: it materially reduces transferred JavaScript and
improves English startup in both clients. This is not merely a split to suppress a
warning. French needs one extra cold request and its React controls become fully
French slightly later; the page renders usable English while waiting.

Three cold runs per viewer/language/version; table values are medians.
kB means decimal 1,000 bytes. All request counts include API requests, preflights
and in-flight assets at the scene checkpoint, not just translations.

| Viewer / language | Requests before -> after | Transferred kB before -> after | Requested-language controls, seconds | Data-backed scene, seconds |
| --- | --- | --- | --- | --- |
| Active / English | 29 -> 29 | 1,099.90 -> 903.24 | 3.90 -> 2.83 | 7.19 -> 6.13 |
| Active / French | 29 -> 30 | 1,105.90 -> 959.98 | 3.97 -> 3.94 | 7.25 -> 6.30 |
| React / English | 13 -> 13 | 634.78 -> 596.46 | 2.00 -> 1.64 | 4.04 -> 3.66 |
| React / French | 13 -> 14 | 633.28 -> 600.40 | 2.04 -> 2.21 | 4.03 -> 3.85 |

The more stable payload comparison, counting completed JavaScript plus the
requested locale JSON (including reported transfer overhead):

| Viewer / language | Before bytes | After bytes | Reduction |
| --- | ---: | ---: | ---: |
| Active / English | 278,536 | 72,876 | 73.8% |
| Active / French | 278,536 | 129,612 | 53.5% |
| React / English | 265,480 | 192,659 | 27.4% |
| React / French | 265,480 | 213,099 | 19.7% |

First contentful paint medians: active English 2.15 -> 2.46 seconds,
active French 2.40 -> 2.46, React English 2.01 -> 1.66,
React French 2.04 -> 1.65. The active HTML is unchanged and paints before its
language code; that metric did not improve. Three samples are not a statistical
performance guarantee. Small differences, especially French controls, are within
host/scheduling variation. Per-run measurements are in
[startup-loading-results.json](startup-loading-results.json).

## Profile and measurement boundaries

- Isolated headless Edge 153.0.4234.32 on this Windows machine; Node 24.19.0.
- 1440 x 1000 CSS pixels, device pixel ratio 1, CPU slowdown 4x.
- CDP network latency 150 ms, download 200,000 bytes/s (1.6 Mbit/s),
  upload 93,750 bytes/s (0.75 Mbit/s).
- HTTP cache disabled and cleared; translation CacheStorage cleared per sample.
  Existing backend SQLite cache and local DE440s were retained. No manual sync.
- Date.now is fixed at 2026-09-01T12:00:00Z in the benchmark only; active viewer
  additionally uses its ordinary fixed-UTC Earth share URL.
- Controls checkpoint: language selector present and document language equals the
  requested language. English remains usable while a non-English file loads.
- Active scene checkpoint: Earth details and the evaluated offline provider badge.
  React checkpoint: real catalog object buttons plus a WebGL draw and clock.
  These are explicitly different existing-client readiness signals, not a claim
  that the two clients have identical startup pipelines or feature parity.
- A 25 ms browser probe records checkpoints; a 200 ms host poll collects network
  totals when readiness is observed. In-flight response bodies are counted to
  that point; headers are included for finished responses. Timing-dependent
  background fetches and CORS preflights can vary request count slightly.
- Large lunar textures/GeoJSON and background orbit work may still be downloading.
  These numbers are NOT full-page completion, time-to-every-IAU-name, FPS,
  peak memory, server concurrency capacity, or a public-host/real-device benchmark.
- Owner /viewer serves uncompressed assets; Vite preview uses gzip. Do not compare
  their absolute payloads as equivalent deployments. Public-mode gzip is already
  implemented, but this slice did not measure a deployed public host.
- Early harness errors (wrong readiness selectors, a pre-HTML null element, and
  a preview origin outside the configured CORS allowlist) were corrected before
  retaining the final samples. No app safeguard was weakened.

## What ships

English strings remain in their existing authored UI/source keys. A small eager
manifest contains only template patterns, versioned file URLs and the ten major
bodies' multilingual search aliases. Both clients request only the chosen
non-English locale. The complete authoring tables remain editable/reviewable but
are no longer imported by browser runtime code.

React production JavaScript fell from 891.46 kB / 264.91 kB gzip to
700.44 kB / 192.14 kB gzip. French adds about 20.11 kB gzip when requested.
Other locale files are emitted as assets, not eagerly fetched. The original
500 kB Vite warning remains because the core React/Three.js chunk still exceeds
it. No threshold, renderer, or dependency was changed.

## Reproduce

Use the project root in PowerShell, the existing setup, and the same local cache.
Terminal 1:

~~~powershell
$env:SOL_SYSTEM_VIEWER_DB_PATH = "$PWD\pilot-data\ssv.sqlite3"
& .\backend\run-backend.bat 8001
~~~

Terminal 2: the same command with port 8000 for React. Terminal 3:

~~~powershell
pnpm --dir frontend run build
pnpm --dir frontend run preview --host 127.0.0.1 --port 5173 --strictPort
~~~

Launch an ISOLATED browser profile, never your personal profile:

~~~powershell
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$profile = "$PWD\frontend\node_modules\.cache\language-benchmark-edge"
Start-Process -FilePath $edge -WindowStyle Hidden -ArgumentList "--headless=new --remote-debugging-port=9225 --user-data-dir=$profile --no-first-run --no-default-browser-check about:blank"
node scripts/startup-loading.browser.mjs current
node scripts/lazy-languages.browser.mjs
~~~

Stop other browser tests while measuring. Set a new sample label rather than
overwriting the recorded before/after runs. A label does not restore older code:
the checked-in-ready compact result preserves this session's measured baseline
(this session's changes are uncommitted).
Raw request inventories stay ignored under frontend/node_modules/.cache/startup.
For a new genuine before/after implementation pair, measure before editing,
rebuild and measure after, then run scripts/summarize-startup.mjs to record those
two labeled results. Do not mix an in-progress measurement with a rebuild.

## Verification and next gate

Loader tests cover deduplication, cached offline reload, wrong-version/corrupt
cache, invalid placeholders, denied storage, bounded timeout, retry, and
latest-choice-wins races. Browser tests check actual selective requests,
slow/failed downloads, unchanged canvas/GPU geometry, paused UTC, focused UTC
drafts, private notes, and cached reload versus English fallback.

Full native-speaker corrections remain a release gate. Do not equate generated
review packets or model-authored wording corrections with human approval.
Next work is a public-pilot release-gate rehearsal followed by a small stranger
usability cohort, not terrain, a renderer rewrite or the 100-light-year map.

Technical references:
- [Chrome DevTools Protocol network measurements](https://chromedevtools.github.io/devtools-protocol/tot/Network/)
- [CacheStorage behavior and secure contexts](https://developer.mozilla.org/en-US/docs/Web/API/CacheStorage)
- [Vite static asset URLs](https://vite.dev/guide/assets.html#new-url-url-import-meta-url)
