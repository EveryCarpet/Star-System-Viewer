# Desktop fresh-install Moon reference

November 17, 2026. Local unsigned Windows preparation,
not publication approval or a new live lunar ephemeris.

## What changed

A fresh desktop profile previously offered only the Sun and eight approximate
planetary display states. Moon exploration required an imported science cache.
The desktop now also supplies a small, immutable, public Moon reference when
the science cache is empty. Existing caches take precedence and are untouched.
No private database, kernel, network sync or additional dependency is required.
The existing fast Moon renderer, search, pins, clock and camera are retained.

The reference source and badge say **Reference snapshot - not current**. Its
compatibility last_synced_at_utc is the reference epoch, not an ingestion time;
the details pane deliberately shows no last cached sync for this object.
The overall status still has no successful remote sync. Current lunar phase,
transit calculations and motion arrows are suppressed for the reference.

## Scientific and display boundaries

The source is the already verified local JPL DE440s kernel, SHA-256
`c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2`.
No new kernel was downloaded and no Horizons request was made to prepare it.
The unchanged validated provider evaluates the two-part JD(TDB) corresponding
to reference UTC **2024-12-31T23:58:50.816085+00:00** (nominal JD(TDB) 2460676.5).
Both Moon NAIF 301 and Earth NAIF 399 are physical centers, not barycenters.
Their vectors share Sun-center origin, ECLIPJ2000 frame, kilometers and km/s.
The file records the actual two-part TDB, kernel source/hash, model, target
relationships, source rules and limitations. Unknown kernel retrieval time
is null, not replaced with the generation date.

The main planetary provider remains the approximate offline model, including
its documented Earth/EMB alias. To keep the surface reference navigable near
that marker, a separate display transform subtracts the same-epoch physical
Earth reference from the Moon reference, then adds the resulting fixed offset
to the current Earth display position. This is **not lunar propagation**.
It does not combine scientific epochs in a new state vector or convert an
EMB into physical Earth. Raw vectors, epochs and source badges remain intact.
The same placement is applied before the first simulation response, avoiding
an initial position jump. A genuine modeled Moon replaces the reference if
an independently configured provider supplies one; this work does not enable it.

## Runtime asset and reproduction

- Runtime JSON: public/assets/data/moon-reference-v1.json (7,562 bytes).
- SHA-256: `1988c5191e149aa385a6eee24023036d4c128753f5b4a8283ed38c9670e6a2d2`.
- Preparation: scripts/prepare-desktop-reference.py.
- Runtime loader: backend/app/desktop_reference_data.py.
- Display transform: public/assets/js/reference-positions.mjs (shared by viewers).

From the project root, with the existing local verified kernel and working
backend environment, choose a NEW ignored output file:

~~~powershell
.\backend\.venv\Scripts\python.exe scripts/prepare-desktop-reference.py --output pilot-data/release-review/my-reference/moon-reference.json
~~~

Preparation refuses overwrite, stays inside SSV, calls the existing validated
provider, and performs no remote requests or database writes. Replacing the
runtime asset intentionally requires reviewing its provenance and updating the
loader's expected hash. No automatic asset regeneration occurs on startup.
Build checks require the exact hash, metadata and bounded size. At runtime a
missing or corrupt reference degrades to the existing nine-body scene, with an
explicit unavailable status. Runtime reference objects cannot be written as
synchronized repository snapshots; the guard runs before any database deletion.

## Sources and attribution

Credit NASA/JPL Solar System Dynamics, NAIF kernel distribution, and Park et al.
(2021), DOI [10.3847/1538-3881/abd414](https://doi.org/10.3847/1538-3881/abd414).
The existing provider records the official NAIF kernel URL. Source-use basis:
[NAIF rules](https://naif.jpl.nasa.gov/naif/rules.html), especially kernel use,
and [credit guidance](https://naif.jpl.nasa.gov/naif/credit.html), reviewed
November 17. This is a numerical JSON derivative, not a modified SPK or bundled
SPICE Toolkit. No claim that these rules license Horizons API output or the
whole project is made. Original upstream terms remain separate from SSV's
Apache-2.0 code license; see THIRD_PARTY_NOTICES.md.

## Verification and remaining gate

Focused tests compare stored physical Earth/Moon vectors to the already captured
independent Horizons fixture at the reference epoch. Existing DE440-vs-DE441
tolerances are unchanged: Earth position <0.001 km, Moon <0.05 km; velocities
<2e-9 and <1e-7 km/s respectively. Tests also cover parent metadata, finite
coordinates, tamper/size checks, no pretend sync, original provider preservation,
failed-reference degradation, shared first-frame placement and live-state replacement.

## Final candidate and checked results

~~~text
pilot-data/desktop-builds/windows-20261117-first-run-b/
  Star-System-Viewer.zip
  dist/Star-System-Viewer/Star-System-Viewer.exe
~~~

- ZIP: 35,568,125 bytes; SHA-256
  `2b163eeb678484ae856bae0fa77d140fc2ece4ac9ce7bee70641fa8b1623296e`.
- EXE SHA-256: `833884d00ebcb36e4b09edb816e7cebf3b198b3da85b7ed538b08660419d38f9`.
- Manifest: 156 files / 80,367,506 bytes, excluding the manifest itself.
- Official isolated Python 3.14.10; no new package, kernel or native dependency.
- Artifact-bound audit: 1,072 embedded Python modules; 708 verified dependency
  modules, 313 verified standard-library modules; 57 native files (28 runtime,
  28 dependency, one generated executable). Source-policy checks pass; distribution
  review still says needs_review, never automatic publication approval.

The final ZIP was extracted into a new folder, tested with a fresh profile and
no cache import, fully closed, reopened with the same profile, then copied to
another program location and reopened again. Each final pass confirmed:

- Authenticated /health and /ready return 200; another unauthenticated browser
  receives 401; POST /api/sync receives 403.
- Ten catalog objects, including the reference; no successful remote sync.
- Earth search, Mare Tranquillitatis search/centering and right-drag Moon viewing.
- Pause/resume; unchanged default approximate provider.
- Real IndexedDB writes, exact synthetic pin/bookmark persistence after restart
  and relocation, and valid JSON export/import.
- Malformed, unsupported, empty and conflicting file-input imports retain exact
  private records. This uses browser file-input automation, not native dialogs.
- Reference provenance, no current lunar phase/transit endpoint, and no claimed
  cached synchronization. Synthetic records are not in the distribution ZIP.
- About/credits navigation, blocked foreign navigation, no uncaught page
  exceptions and no external page/data requests during the measured scenarios.
- Normal process closure, exit 0. All 156 files match their manifest in the
  original, ZIP-extracted and relocated copies; legal copies match source.

Moon-drag requestAnimationFrame samples on this host had median about 5.6 ms
and p95 about 5.6-5.7 ms with test focus emulation. This is a browser scheduling
measurement, not a universal rendered-FPS guarantee or a clean-machine benchmark.

Validation:

- Backend full suite, working Python 3.12: **933 passed in 41.68 s** (serial run).
- Backend full suite, release Python 3.14: **933 passed in 43.61 s**.
- JavaScript node:test suite: **85 passed**.
- React tests: **11 passed**.
- TypeScript / Vite production build: passed. The existing 500 kB warning stays
  visible (main chunk 702.08 kB / gzip 192.65 kB); threshold unchanged.
- Generated reference reproduces byte-for-byte. Independent fixture residuals:
  Moon 0.0022312 km and 5.865e-9 km/s; Earth 0.000017623 km and 7.013e-11 km/s,
  all within the existing cross-model tolerances.
- Project-only Git whitespace check passed. Owner SQLite and all three protected
  prior ZIPs retain their recorded hashes. No commit, push, account or deployment.

Full logs/receipts: pilot-data/release-review/desktop-first-run-20261117/.
Synthetic profile and screenshots: pilot-data/desktop-rehearsals/first-run-20261117-b/.
Original NAIF rules/credit HTML and URL/time/hash receipts are retained under
the release-review source-rules directory, not substituted with an image license.

Earlier attempts remain visible: the first asset check rejected the new JSON
until an exact hash-verified allowlist exception was added. Candidate A then
passed, but visual QA found misleading cached-reference wording; B corrects it.
A later relocation launch exited 1 before CDP was reachable while a full suite
was also exercising the same ports. No native error was captured; port
contention is a likely explanation, not a proven diagnosis. The unchanged B
package passed serial retry and normal closure. A concurrent suite skipped its
two occupied-port guards; the final serial suite above ran all 933 tests with
no skips. Do not run the port-binding tests and GUI rehearsal concurrently.

To reproduce the isolated GUI check from the project root (two terminals):

~~~powershell
# Terminal 1: choose a NEW test profile under this project.
.\scripts\packaged-desktop-rehearsal.ps1 -Package 'pilot-data/desktop-builds/windows-20261117-first-run-b/dist/Star-System-Viewer' -Profile 'pilot-data/desktop-rehearsals/my-reference-check'
# Terminal 2, after the launcher reports its PID:
node scripts/desktop-smoke.mjs pilot-data/desktop-rehearsals/my-reference-check --reference
~~~

This test-only loopback CDP port is not enabled by the ordinary app launcher.
Developer checks also include `python -m pytest backend/tests -q`, the scripts
using node:test, and `pnpm --dir frontend run test` / `run build` from the root.

## Files and remaining scope

- Backend: models.py adds a same-epoch physical reference-parent anchor;
  desktop_reference_data.py validates the bounded immutable asset;
  desktop_runtime.py uses it only for an empty cache;
  repository.py rejects accidental persistence before any DELETE;
  viewer.py keeps its placement and provenance separate from current calculations;
  release_checks.py requires the exact runtime asset.
- Runtime assets: data/moon-reference-v1.json, js/reference-positions.mjs and
  reference-only provenance in js/data-status.mjs. .dockerignore narrowly includes
  the public JSON in the existing validated asset graph; no image was deployed.
- React: types/api.ts, types/reference-positions.d.ts, lib/simulationData.ts,
  components/SystemViewer.tsx and MetadataPanel.tsx share display placement
  without changing raw vectors or rebuilding the renderer.
- Preparation/verification: scripts/prepare-desktop-reference.py,
  desktop-smoke.mjs, reference-positions.test.mjs, data-status.test.mjs,
  react-simulation.test.mts; backend/tests/test_desktop_reference.py,
  test_desktop.py and test_release_checks.py.
- Documentation: README.md, docs/desktop-package.md, this report,
  windows-release-runtime.md, root/backend THIRD_PARTY_NOTICES.md.

No current Moon propagation, new satellite population or new terrain was added.
The Earth/EMB compatibility alias remains explicit. New canonical source notes
remain original English where the existing translation system has no reviewed
translation; they are not falsely labeled native-speaker-reviewed.

Clean-laptop and native Open/Save dialog acceptance remain separate, deferred
checks. Passing on the developer's machine is not clean-machine certification.
Final distribution review and owner publication approval also remain open.
The next concrete step is the clean-laptop acceptance run against this exact
ZIP, including prerequisites, private-data restart and native JSON Open/Save.
