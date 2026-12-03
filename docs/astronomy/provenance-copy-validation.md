# Provenance copy and language validation

Date: 2026-09-25.

## Scope and outcome

This is a UI-copy consistency pass after the controlled provider-selection work,
including a narrow React development-server fix discovered during verification.
It does not activate DE440s, change astronomy calculations, promote a provider,
modify renderer/camera/clock behavior, add dependencies or deploy the application.

Six explanations now consistently state:

- NASA/JPL's 1800-2050 approximation is the default, even when a kernel exists.
- DE440s needs explicit development opt-in. Shadow comparison does not move the
  displayed bodies. The actual-provider badge remains authoritative.
- Approximate "Earth" is still an Earth-Moon-barycenter compatibility alias;
  the Moon remains cached. Opt-in DE440s can supply separate centers.
- A request containing unsupported physical centers falls back as a whole;
  a planetary-system barycenter is not substituted for a physical center.
- Only states returned by the clock provider are recalculated at the selected
  UTC. Cached source epochs and parent-relative display approximations remain
  distinct. Body markers are enlarged; distances remain proportional.
- The approximate model uses JD(UTC) directly; DE440s uses converted two-part
  JD(TDB). Heliocentric J2000 ecliptic and Earth-centered TEME must not be confused.

Arabic, Simplified Chinese, French, Russian and Spanish explanations were updated.
Six controlled-provider failure reasons plus their wrapper now translate while
preserving the exact original diagnostic. Unknown reasons remain verbatim.
Human/native-speaker review is still pending; none was fabricated.

## Changed modules

- `backend/app/viewer.py`: two HTML explanations only.
- `frontend/src/App.tsx`, `frontend/src/components/SimulationControls.tsx`:
  cached-body caveat and shared default-provider explanation.
- `public/assets/info/index.html`: calculated states, limitations and time/units.
- `public/assets/js/ui-messages.mjs`, `ui-prose-messages.mjs`,
  `diagnostics.mjs`: translated explanations and one recognized wrapper.
- Generated `public/assets/js/locales/*.json` and
  `public/assets/js/translation-manifest.mjs`: 536 keys, one lazy file per locale.
- `scripts/provenance-copy.test.mjs`: five focused regression tests.
- `scripts/i18n.browser.mjs`: checks revised viewer/About explanations in six
  languages and preserves report text.
- `scripts/lazy-languages.browser.mjs`: correct default-provider expectation,
  deterministic React epoch, useful readiness-failure diagnostics, both new
  explanations in all six languages.
- `frontend/vite.config.ts`: allow generated locale JSON during development.
  Imported shared JavaScript was already allowed, but its dynamically fetched
  JSON returned 403. Only the locale directory and frontend root are allowed;
  the repository root, backend caches and raw assets are not exposed.
- README and language/provider documentation: current scope and validation.

Old generated locale hashes are replaced by the existing translation build script;
raw assets and private data are not removed.

## Validation environment

Windows, existing Python virtual environment and pnpm dependencies. Test APIs on
127.0.0.1:8000 and :8001 used public/read-only mode, the approximate default, no
usage collection and a copied public 60-object cache. Vite ran on :5173. Browser
checks used a fresh headless Edge profile on :9225, not the owner's browser.
Temporary files are ignored under `pilot-data/provenance-copy/`.

No upstream ingestion, credentials, paid service, kernel download or install was
needed. Private annotations/IndexedDB in the owner's profile were not accessed.
The public API intentionally disables the secondary React viewer's old satellite
endpoint; this session's browser checks do not claim successful satellite loading.

## Checks

Baseline: 378 Python tests and the production build passed before editing.

Run the documented Python suite, shared JavaScript suites, React tests, build
and release checks from the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
node --test scripts/i18n.test.mjs scripts/i18n-coverage.test.mjs scripts/diagnostics.test.mjs scripts/translation-review.test.mjs scripts/translation-loader.test.mjs scripts/workspace.test.mjs scripts/data-status.test.mjs scripts/simulation-clock.test.mjs scripts/universal-search.test.mjs scripts/lunar-navigation.test.mjs scripts/catalog-view.test.mjs scripts/share-links.test.mjs scripts/viewport-paths.test.mjs scripts/viewer-viewport.test.mjs scripts/provenance-copy.test.mjs
pnpm --dir frontend test
pnpm --dir frontend build
$env:PYTHONPATH = "$PWD\backend"
.\backend\.venv\Scripts\python.exe -m app.release_checks
```

With the isolated browser/test servers already running:

```powershell
$env:SSV_PILOT_ORIGIN = "http://127.0.0.1:8001"
node scripts/i18n.browser.mjs
node scripts/lazy-languages.browser.mjs
curl.exe -f http://127.0.0.1:8001/health
curl.exe -f http://127.0.0.1:8001/viewer
```

Final results:

| Check | Result |
| --- | --- |
| Python suite | 378 passed in 10.27 seconds |
| Shared JavaScript unit suites | 76 passed, including 5 new copy regressions |
| React unit suites | 9 passed |
| TypeScript / production build | Passed |
| Release asset checker | Passed: 34 assets, 13,938,303 bytes; 536 keys per locale; 9,085 official lunar records |
| Six-language viewer/catalog/About browser suite | Passed |
| Active and React lazy-language browser suite | Passed, including all six corrected explanations |
| HTTP health/viewer/About, test ports 8000 and 8001 | All 200 |
| Vite generated French JSON | 200; unrelated project README request remains 403 |
| Project-scoped whitespace diff check | Passed; Git reports existing LF/CRLF conversion notices |

Browser checks covered delayed and failed dictionary requests, retry, cached
reload, missing-cache English fallback, canvas identity, unchanged WebGL upload
counts during switching, no new API requests caused by switching, paused UTC and
unfinished UTC fields, private drafts, report text, official lunar names, Earth
search and pause/resume. No uncaught JavaScript exceptions were reported.

Visual inspection of narrow Arabic About (390 x 844) found readable wrapping and
no horizontal overflow; desktop React (1440 x 1000) displayed the new explanation
and the scene together. Screenshots are in the ignored session artifact directory.
These checks exercise browser DOM events, not hardware pointer input or
interactive frame-rate claims.

The React bundle is 700.83 kB / 192.27 kB gzip (baseline 700.44 / 192.14 kB).
The existing 500 kB warning remains; it is not suppressed. Locale JSON stays lazy.
This was not a new before/after throttled startup benchmark.

File hashes checked against the beginning of this session confirm no changes to
backend services, time conversions, provider selection, renderer implementation,
camera/clock logic or private storage modules. Reversing only the declared text
substitutions in the backend viewer, React App and About reproduces their original
file hashes. Existing unrelated working-tree edits were preserved. No commit
or deployment was made.

## Independently discovered release blocker

Resolved in the subsequent trajectory-boundary slice. The reproduction and
failed-run evidence below are retained as history; see
[the fix and validation](trajectory-boundary-validation.md). The language test
now uses the formerly failing :00 epoch rather than the :01 workaround.

The first React browser runs failed while waiting for trajectories. The API
returned HTTP 422 for a valid current epoch. This is unrelated to translations:
`EphemerisTrajectoryService._build_trail` divides a clipped date window into
128 intervals using rounded Python timedeltas, then multiplies that rounded
interval back to the final sample. Some endpoints overshoot the provider's
upper coverage boundary by 64 microseconds in the reproduction below. The approximate provider correctly
rejects the invalid sample, but the whole trail request fails.

Reproduction with the approximate provider:

```powershell
curl.exe -sS "http://127.0.0.1:8001/api/orbits?objects=neptune&at_utc=2026-09-01T12%3A00%3A00Z"
```

Expected current defect: HTTP 422, claiming the approximate date range even
though the requested epoch is valid. The preceding implementation was unchanged
by this pass. Current positions still load; trajectories do not.

The language-cache test now explicitly selects 2026-09-01T12:00:01Z, a verified
epoch with eight available major-body trails, before testing language switching.
This isolates a language test; it is not a fix or a claim that other dates work.
No failing scientific test was deleted and no warning threshold was raised.

## Remaining gates

Do not treat this pass as public-release approval. Fix the trajectory sampling
endpoint defect with a focused regression test first. Then resume the existing
Linux/container and actual-host release gates, source/asset redistribution
review, privacy/contact/monitoring readiness and the small consenting stranger
cohort described in `docs/public-pilot.md`. No tutorial, terrain, distant-star
expansion, default-provider promotion or new hosting account is required here.

The single next task is to bound every sampled trajectory epoch to its declared
window, including exact endpoints, and verify both providers at coverage edges.

That task is now complete; the next release gate is the local Linux/container
packaging rehearsal, not a new visualization feature.
