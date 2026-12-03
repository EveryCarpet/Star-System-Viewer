# Windows family-test candidate

November 18, 2026. Requested scope: make named asteroids and public CelesTrak
satellites available in the self-contained Windows download for private family
testing. No account, hosting, deployment, purchase or publication was performed.

## What is restored

- Empty desktop profiles have 28 objects: Sun, eight planetary display states,
  the physical-center Moon reference, and 18 named asteroid references.
- Asteroid vectors are genuine previously captured public Horizons vectors at
  August 3, 2026, not invented positions or current ephemerides. Only an explicit
  public-ID/numeric-column allowlist is exported read-only; private names, notes,
  profiles, unrelated objects and the database itself are not distribution inputs.
- Source/reference markers are separate from clock-driven states. Their epochs
  remain visible; no current transit/motion estimate is made from a reference.
- The belt density guide now loads at startup when its existing checkbox is on.
  Its dots remain clearly identified as deterministic display samples.
- The authenticated desktop permits only the two satellite overlay GET endpoints
  through a modern provider. General remote/JPL refresh stays blocked; hosted
  public-mode restrictions, cookies, origin guards and private storage are retained.
- Satellite data loads only after enabling the layer. It is not fetched by merely
  searching Earth or a lunar feature and is never downloaded per rendering frame.

## Modern satellite path

CelesTrak compressed GP CSV -> shared persistent SQLite source guard/cache ->
existing OMM validation and SGP4/WGS-72 -> Earth-centered TEME km/km/s -> the
unchanged viewer transform. No five-digit internal identifier, fabricated TLE,
new orbital algorithm, renderer rewrite or additional dependency is introduced.
The sample is bounded to 144 objects and six existing groups; tracks default
to 72 objects and 72 samples. This is not the full public catalog.

The cache table satellite_csv_groups is additive and included in the backup
fingerprint. Its records are separate from legacy TLE records. The existing
provider-wide lease, stop state, two-second pacing and two-hour interval are
shared with the catalog adapter. Cache replacement and lease completion commit
atomically; failures do not replace good data. Malformed/oversized CSV, unknown
frames, non-finite elements and duplicate IDs are rejected. Elements farther
than seven days from evaluation are not displayed. Stale-but-within-limit cached
elements can be evaluated offline with explicit refresh warnings.

No 403/404/redirect retry or alternate-domain workaround exists. Restart retains
the guard and cooldown. Multiple devices/independent applications behind one
public IP cannot coordinate merely by having separate local caches; upstream
failures must still stop downloads. A stopped provider needs human review.

Positions are evaluated when the layer loads, not advanced by the planetary
simulation clock. Phase/clock accuracy is not implied. Ownership is optional
cached SATCAT enrichment, never inferred from the satellite name or orbit.
Catalog-only /catalog inspection remains independent of this bounded overlay.
The separate full SATCAT dataset is not automatically downloaded.

## Sources, preparation and privacy

- Runtime asteroid file: public/assets/data/asteroid-references-v1.json,
  54,022 bytes, SHA-256
  2e8af0b66c9ddb8a661a45108e1526c51e0435307439069873bcc94c8de350fb.
- Reproduction: scripts/prepare-asteroid-references.py --source-cache followed
  by a verified project-local science cache and --output a NEW project-local
  file. It reads explicit numeric columns using read-only SQLite, canonical
  BODY_DEFINITIONS names and a fixed 18-ID allowlist. No source notes, private
  names or unrelated records are copied. The raw cache stays local.
- Current [JPL SSD FAQ](https://ssd.jpl.nasa.gov/faq.html) states data are public
  domain, asks citation and disclaims endorsement. This selected reuse basis
  was checked again; it supersedes the older permission-question note only
  for this numerical public reference scope.
- [CelesTrak policy](https://celestrak.org/usage-policy.php), updated November
  16, requires compressed CSV where possible, at least two-hour GP intervals,
  and immediate stop/report on non-200 machine responses. No satellite cache
  is bundled; the app fetches directly only when requested.
- Source originals and scientific epochs are retained; new explanatory text
  falls back to original English where no reviewed translation exists.
- Moon fast rendering, camera state, clock controls and private saved places
  are preserved. No cloud upload or usage analytics is enabled.

## Port message

The reported port-8766 error is an intentional refusal to use an already occupied
rehearsal port. The normal double-click app uses 8765 and its stable private origin.
No listener on either port was found at the start of this session. Close the
other SSV window before retrying; never erase the profile or silently change
ports. An earlier rehearsal had a port-contention failure, so that screenshot
may be its dialog rather than a new default-launch defect.

## Validation

Initial focused checks: 147 passed; public asteroid/privacy checks: 7 passed.
A real bounded request loaded 144 CelesTrak objects across all six groups,
including ISS, with no warnings. The frozen test will reuse this isolated public
test cache rather than download the same update twice. No test cache is a ZIP input.
Final candidate:

~~~text
pilot-data/desktop-builds/windows-20261118-family-a/Star-System-Viewer.zip
~~~

- ZIP: 35,591,060 bytes; SHA-256
  `8d6beedb4bcd2ec63647440e97109947795203d56eb02de774c06e2b3d9c52b2`.
- EXE SHA-256:
  `65c6bf73e9a24685ffcf4f13c8a270ae3eb4b199a8d6bc42480c3c98d82fc787`.
- Manifest: 157 files / 80,442,336 bytes, excluding the manifest itself.
- Original official Python 3.14.10 runtime and all dependency inputs are retained.
  No new dependency or kernel was installed or bundled.
- Full backend suite: **954 passed** on working Python 3.12 (44.19 s) and
  release Python 3.14 (45.29 s), with no skipped tests.
- JavaScript: **87 passed**; React: **11 passed**.
- TypeScript/Vite production build passed. The existing 500 kB warning remains
  visible: main chunk 702.14 kB / gzip 192.67 kB. No threshold change.
- Both public reference assets reproduce byte-for-byte from their documented
  inputs. The asteroid source file contains no private fields or cache path.
- Owner SQLite and protected previous ZIP hashes are unchanged. Project-only
  whitespace check passed. No commit, push, deployment or external account.

The actual ZIP was extracted and run with Python/Node removed from PATH:

1. Public-only CSV test cache, zero cached natural objects: 28 bundled/catalog
   bodies, Vesta/Earth/lunar search and centering, ISS and modern OMM provenance,
   pause/resume, real private IndexedDB writes and JSON backup round-trips passed.
2. Complete process close/reopen: exact pin coordinates/bookmarks persisted,
   Vesta and ISS remained findable, bad/empty/conflicting backups did not erase
   private records, and normal closure returned exit 0.
3. A separate completely empty profile, without any GP or science cache:
   28 offline objects, asteroid/lunar navigation, saved places and clock passed.
   Satellite source controls are available, but no download occurs until enabled.

The six originally downloaded CSV groups were reused in the satellite GUI tests.
The complete public_catalog_downloads rows retain SHA-256
`d59a293b2cfbb91f21bbb7ddcb43197e16dbc45c7153565f52bdfa2d163443b0`
before and after first use/restart: no duplicate source request or ingestion.
The empty-profile test had zero download records and zero CSV groups afterward.
Both had zero persisted natural-body records: public references are runtime-only.
Natural-body /api/sync status is separate from the satellite cache's source
epoch/ingestion details; loading satellites does not constitute a JPL body sync.

Each successful frozen pass checked authenticated health/readiness 200, external
unauthenticated access 401, blocked general sync 403, foreign navigation refusal,
About/credits, and no uncaught page exceptions. Page requests remained local.
Moon right-drag requestAnimationFrame intervals had median about 5.6 ms on this
host; this is not a universal rendered-FPS or clean-machine benchmark.

One initial GUI attempt hit a smoke-test race: it queried the previous page's
simulation status after reload, then read the new page before its notice existed.
The failure screenshot/log are preserved. Waiting for the actual page-load event
and notice fixed the test; the packaged executable was unchanged. Subsequent
first/restart/empty-profile checks passed. Rehearsal ports were not used by the
full test suites concurrently.

Evidence: pilot-data/release-review/desktop-family-20261118/; synthetic profiles
and screenshots: pilot-data/desktop-rehearsals/family-20261118-a/ and
family-20261118-empty/. Original CelesTrak/JPL policy pages and URL/time/hash
receipts are retained in the source-rules evidence subdirectory.

## Modules changed

- services/desktop_satellites.py: bounded modern parser, guarded cache, existing
  SGP4 adapter, source epochs and sampled tracks.
- services/public_catalog_provider.py and public_catalog_repository.py:
  allowlisted compressed CSV and transactional cache; backup_verification.py
  includes its additive table in recovery fingerprints.
- desktop_runtime.py: only two authenticated desktop satellite GET routes and
  reference defaults; public website policy remains unchanged.
- desktop_asteroid_data.py and scripts/prepare-asteroid-references.py:
  immutable verified asset and read-only allowlisted extraction.
- models.py/repository.py: additive provenance/reference fields and prevention
  of accidental reference persistence as a synced body cache.
- viewer.py, reference-positions.mjs, data-status.mjs, pilot-client.mjs:
  safe desktop controls, explicit reference semantics and OMM metadata; initial
  belt load fixed without rewriting camera/renderer code.
- React types, simulationData.ts and MetadataPanel.tsx: compatible reference
  metadata and real-state replacement without rewriting scientific vectors.
- release_checks.py/.dockerignore: narrow exact-hash public asset inclusion.
- Tests: new desktop satellite/asteroid suites, updated desktop expectations and
  JS reference/provenance checks. desktop-smoke.mjs adds family/ISS/Vesta checks.
- README, packaged instructions, root/backend third-party credits and this report
  document the exact scope and sources.

## How to test the candidate

Send/extract the entire ZIP, not the EXE alone. Keep _internal beside the EXE.
Close other SSV desktop windows and double-click Star-System-Viewer.exe.
No Python, Node or Docker installation is required; the existing Windows/.NET/
WebView2 prerequisites still apply. Do not bypass security warnings blindly;
the application is unsigned. Its normal stable profile uses port 8765.

Search Vesta or Ceres and choose the result. Then enable the CelesTrak satellite
sample, allow first loading to finish, and search ISS. Inspect source/epoch
details and the lower-precision badge. Test Moon navigation and a private pin,
close the application completely, reopen, and confirm the pin remains.

Known limitations: named asteroid/Moon references are not current ephemerides;
satellite states evaluate only when loaded and are separate from the planetary
clock; the sample is not the full catalog; ownership may be unavailable; dense
satellite labels can overlap. Source failure stops future requests for human
review; repeatedly reopening does not clear it. No private data enters the ZIP.

Clean-laptop and native Open/Save dialog acceptance remain separate checks.
This is an unsigned private family test, not a signed or approved public release.
