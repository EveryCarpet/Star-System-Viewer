# Public artificial-object catalog

## This slice

Open `http://127.0.0.1:8000/catalog`, or use the **Public artificial-object catalog** link in either viewer. This is a separate Earth-centered inspection view; it does not change Moon rendering or replace the existing satellite sample.

1. In local owner mode, click **Sync catalog** on first use. This checks CelesTrak's small update directory and downloads the full public SATCAT CSV when needed, not just a hard-coded spacecraft list. Public mode is read-only and cannot download source data.
2. Search names, numeric catalog identifiers, international designators, or owner names/codes. Filter spacecraft/payloads, rocket bodies, debris, unknown types, activity, owner code, orbit center and unavailable elements.
3. Select a record. Metadata works even without a position.
4. For an eligible Earth-orbit object, click **Load / refresh public orbit**. This requests that object's public GP data in OMM-keyword JSON, caches it, and computes a local state and trajectory.
5. Change **Inspection time (UTC)** and **Evaluate locally**, or use **Now** / **Use element epoch**. Those actions NEVER contact CelesTrak.
6. Drag the canvas to rotate the projection; wheel to zoom. Reset fits the selected path. This view is a paused, explicitly dated inspection, not continuous live tracking.

The first verified download on 2026-09-05 contained **70,580 catalog records**. That count includes history and non-Earth entries, not 70,580 currently orbiting spacecraft. Records marked decayed are hidden by default, can be searched explicitly, and are not plotted.

## Data sources and attribution

Public-release scope is still unresolved. The
[2026-10-02 review](../release/source-use-review-2026-10-02.md) distinguishes download
limits from downstream redistribution permission and records owner-refresh
stop-on-error/redirect gaps. No provider was contacted and no new catalog was
downloaded. The SATCAT/OMM stop-on-error/redirect gaps are now addressed by the
[persistent refresh guard](../release/catalog-refresh-safety.md); source-use
permission and other providers' ingestion-policy gates remain open.

- Catalog source: [CelesTrak SATCAT](https://celestrak.org/satcat/), using its linked [full CSV](https://celestrak.org/pub/satcat.csv).
- Field meanings: [SATCAT format](https://celestrak.org/satcat/satcat-format.php), [operational status](https://celestrak.org/satcat/status.php), and the existing project's SATCAT owner-code mapping.
- Orbital source: [CelesTrak GP formats](https://celestrak.org/NORAD/documentation/gp-data-formats.php). An explicit numeric `CATNR` and `FORMAT=JSON` are used.
- Refresh behavior: [CelesTrak usage policy](https://celestrak.org/usage-policy.php).
- Calculation: existing [python-sgp4](https://github.com/brandon-rhodes/python-sgp4), MIT-licensed, using its OMM initializer and default WGS-72 constants. No new dependency.
- Arithmetic verification: [Vallado et al., Revisiting Spacetrack Report #3](https://celestrak.org/publications/AIAA/2006-6753/), satellite 00005 reference case.

Credit CelesTrak and the upstream public GP data, and retain source URLs and epochs. Freely accessible data is not automatically an unrestricted redistribution license. This slice caches data locally, does not commit or republish the downloaded catalog, and does not assert a new license over upstream data. Review the linked policies before any future distribution.

## Architecture

`CatalogProvider` supplies metadata. The distinct `EarthElementsProvider` supplies Earth GP elements. Both have a CelesTrak adapter. Neither planetary ephemerides nor future lunar/interplanetary spacecraft are forced into SGP4.

`PublicCatalogRepository` stores normalized searchable records, per-resource download status, validated OMM elements, a persistent provider refresh guard and the last successful SATCAT update check in five SQLite tables. A sixth table now stores bounded legacy TLE group responses behind the same guard. Each replacement is transactional. Existing astronomical tables and cached states are untouched.

`PublicCatalogService` owns ingestion decisions and local state evaluation. It is injected once into a dedicated FastAPI router. Every GET is local-only. Source access is confined to local owner-mode sync POSTs and the owner CLI. Public mode blocks refresh POSTs.

The default SQLite file remains `backend/sol_system_viewer.sqlite3`; `SOL_SYSTEM_VIEWER_DB_PATH` still overrides it. It is ignored by Git. No account, cloud database, kernel, bulk checked-in dataset, or new package is introduced.

### Refresh and failure behavior

- SATCAT: minimum 12 hours between directory checks, including failures. Unchanged/older advertised revisions skip the full CSV. New downloads must match the directory byte count and explicit UTC modification time before replacing cached records.
- GP: minimum two hours per object between attempts, including failures and empty responses.
- Distinct GP requests also have a two-second pacing guard.
- Cooldowns are persisted before remote I/O, so restarts and concurrent clicks cannot bypass them.
- The owner catalog page checks local status once per hour while visible and initiates a directory check only when the 12-hour minimum has elapsed. Public mode disables this source refresh. There is no background scheduler when SSV is closed.
- Orbital data is refreshed on user request, not automatically on every object selection or time change.
- Invalid/empty catalog responses and download failures leave the last successful cache intact and expose the error. A genuine empty GP response replaces that object's old elements with no position.
- The SATCAT/OMM adapter refuses redirects and accepts exactly HTTP 200. Any
  request/validation failure stops both resources in the same SQLite cache until
  deliberate terminal recovery. The guard survives restart and backup/restore;
  an interrupted worker also requires review. Recovery preserves all cooldowns.
  See [the operator commands and limits](../release/catalog-refresh-safety.md).
- Offline search and local propagation work after successful caching. There is no fabricated orbital fallback.

The older capped TLE sample remains a compatibility path, disabled publicly.
Its six groups now use persistent two-hour caching and the same stop/cooldown
guard as this catalog, including across restarts. Ownership is read locally from
SATCAT rather than fetched again by group. See [legacy safeguards and remaining
limits](../release/catalog-refresh-safety.md). Its TLE identifier, element-age and
frame-overlay limitations remain; it has not been migrated to this OMM renderer.

## Scientific boundaries

- Positions: kilometers from Earth's center; velocities: kilometers per second.
- Frame: TEME (True Equator, Mean Equinox), not Earth-fixed coordinates and not heliocentric J2000 ecliptic coordinates.
- Time: requested timestamps must have an explicit UTC offset. CelesTrak's offset-less OMM epoch is interpreted as UTC because its published format defines it that way. No TT/TDB conversion is needed for this SGP4 path.
- CelesTrak omits redundant OMM keywords. This adapter supplies only its documented Earth/TEME/UTC/SGP4 defaults and rejects explicit incompatible values.
- Source epoch, source-file modification time, last update-check time and SSV ingestion time remain separate. An unchanged-directory check does not relabel old records as newly ingested. New SATCAT downloads require Last-Modified matching the directory; missing GP Last-Modified remains null.
- Catalog identifiers in this OMM path are decimal strings, not five-digit TLE substrings. The SGP4 library has legacy internal ID storage restrictions; this adapter gives the engine a neutral internal ID because this field has no effect on the dynamics. The full external ID is preserved in this path; the separate legacy overlay retains its old TLE IDs. Tests verify that a nine-digit identifier has identical numerical dynamics.
- The path contains 73 samples over roughly one orbital period beginning at the selected UTC. It is an orbit trajectory, not a surface ground track. A failed sampled path is omitted rather than connected across bad points.
- Seven days either side of the element epoch is a conservative application display cutoff, NOT an assertion of seven-day accuracy. Beyond one day a warning appears. Maneuvers, drag and old elements can cause substantial errors sooner; covariance and quantitative uncertainty are unavailable.
- Earth is a transparent spherical reference using the propagator's WGS-72 radius. Paths behind it remain visible. Earth and distances use one linear scale; the selected gold marker and labels are enlarged. There is no geographical Earth orientation, terrain or collision-risk calculation.

## Withheld or unavailable locations

Original catalog fields are retained, including `DATA_STATUS_CODE`, orbit center, status and type. NEA, NIE and NCE mean unavailable public elements in this feature, not proof of a military mission. These records receive neither a GP fetch nor a synthetic position. Non-Earth, docked, landed and decayed records remain metadata-only for this provider.

The application does not infer military roles from names, turn catalog apogee/perigee into a guessed location, search for withheld trajectories, or plot zero vectors as stand-ins. Publicly available orbital elements are the only input to propagation.

## API

- `GET /api/public-catalog/status`: cached counts, catalog download status, refresh_guard and additive catalog_update_check metadata. The last successful check is distinct from the last attempt and actual ingestion.
- `POST /api/public-catalog/sync`: refresh metadata if permitted.
- `GET /api/public-catalog?q=ISS&center=EA&limit=50&offset=0`: local paged search.
- Optional search filters: `object_type`, `activity`, `owner`, `unavailable`, `include_decayed`. Empty `center` searches all centers.
- `POST /api/public-catalog/25544/sync-orbit`: fetch public OMM if eligible and due.
- `GET /api/public-catalog/25544/state?at_utc=2026-09-05T00%3A00%3A00Z`: local UTC state, trajectory, metadata and provenance; unavailable positions are null.

A catalog record is not evidence that public orbital elements exist for it. Conversely, public analyst/SupGP objects absent from SATCAT are not yet imported by this slice. Full-catalog OMM ingestion, orbital-class/mission-role filters and simultaneous multi-object drawing are not claimed complete.

## Validation

From the repository root in PowerShell:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
node --test scripts/catalog-view.test.mjs
node scripts/universal-search.test.mjs
node scripts/lunar-navigation.test.mjs
node scripts/simulation-clock.test.mjs
pnpm --dir frontend run test
pnpm --dir frontend run build
curl.exe -f http://127.0.0.1:8000/health
curl.exe -f http://127.0.0.1:8000/catalog
```

Tests use isolated temporary databases and injected fixture providers, never live upstream downloads. The SGP4 reference tolerance is 0.00001 km (1 cm) and 0.00000001 km/s, testing arithmetic agreement rather than real-world tracking accuracy.

The optional live browser test requires the API, one catalog sync and cached ISS elements, plus the isolated Edge debugging session documented in `docs/architecture/react-search.md`:

```powershell
node scripts/catalog-browser.test.mjs
```

It reuses cached data and checks cooldowns rather than repeatedly downloading the full catalog. Screenshots stay under ignored `frontend/node_modules/.cache/catalog-verification/`. The live unavailable-record check uses public AENEAS, 38760, currently marked NEA; update that test if the authoritative record changes.

An additional legacy-viewer diagnostic is retained as `node scripts/catalog-browser.test.mjs --backend-viewer`. In this session it reached pause/resume, Earth and lunar-feature navigation, but timed out during deep-Moon pointer handling or screenshot readback in isolated software-rendered Edge. That check is **not passed**, and hardware Moon frame rate has not been established. The new catalog browser checks pass independently. The React search browser suite also passed. The catalog implementation changes no lunar rendering code.

Session validation: 57 backend tests, 16 shared JavaScript tests, 8 React tests and the production build passed. `/health`, `/viewer`, and `/catalog` returned HTTP 200. The existing production bundle-size warning remains. A ten-request full-catalog local HTTP search sample averaged about 230 ms on this machine; this is an observation, not a performance guarantee.

## Next bounded step

Replace the legacy capped TLE renderer feed with filtered, cached OMM selections from this catalog, preserving a separate Earth-centered frame and a bounded draw budget. That completes the migration before tackling private IndexedDB SurfaceAnnotations, elevation queries, surface assets and terrain LOD.
