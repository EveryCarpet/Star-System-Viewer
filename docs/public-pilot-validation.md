# Public-pilot validation record

## Guarded release-image rehearsal: October 5-6, 2026

**Local technical rehearsal completed; not deployed or approved for public release.**
The October 5 image includes both directory-first SATCAT update checks and the
shared persistent legacy-satellite request guard. The usage limit interrupted the
final browser-process-restart check, cleanup and documentation; these were completed
on October 6. No renderer, astronomy, dependency or Dockerfile change was required.
The working tree remains uncommitted; no release commit has been selected.

### Exact artifact

- Context desktop-linux, Docker 29.3.1, Linux amd64, Python 3.12.14.
- Tag: ssv-rehearsal-20261005-0744:local.
- Image ID: sha256:76b8534fcca8a79665650280b69b559c1512a1249324c875d5dc1e09d8cb526c.
- Unchanged base: python:3.12-slim@sha256:f77ac9e44ae96ef2c90b8053ea08c31f8be030f824196b0ae4db6d462c84e51f.
- All 84 packaged application/asset/requirements files matched the source hashes.
  They still matched when the rehearsal resumed on October 6.
- Strict copied-package validation passed: 34 runtime assets, 13,938,755 bytes,
  five 536-message locale dictionaries and 9,085 official lunar features.

Evidence is retained locally, ignored by Git, in
pilot-data/rehearsals/20261005-0744/. It includes image/container inspections,
build output, complete test logs, software notices, image-file hashes, the
public-copy linux-final-backup.sqlite3, recovery fingerprints and viewer-earth.png.
Do not substitute an earlier image or later rebuild for this exact artifact.

### Isolation and completed checks

All containers used UID/GID 10001, read-only root, 1 CPU, 1 GiB RAM,
128 PID limit, dropped capabilities, no-new-privileges and 16 MiB temporary /tmp.
SQLite temporary work used the dedicated /var/data volume.
Only the public-copy seed was mounted read-only for restore. Owner databases,
ordinary servers and personal browser profiles were not used.

Notice collection, seed restore, empty-cache startup and the synthetic Linux
request-guard check used network none. Seeded HTTP/browser tests used Docker's
normal bridge, published only on 127.0.0.1:8002. This binding is NOT an outbound
firewall. Public restrictions, unchanged request-guard records and exact database
comparisons established that the tests did not refresh astronomy sources.
No GP/SATCAT/JPL dataset or kernel was downloaded.

| Check | Actual result |
| --- | --- |
| Pinned Docker build and strict package check | Passed; unchanged dependency layer reused |
| Actual Linux pip check | No broken requirements |
| Notice collection in the actual image | 153 files / 1,784,732 bytes; 19 Python distributions, 87 Debian packages; no collection issues |
| Independent notice verification | Every member's bytes/hash, ZIP membership and archive hash verified |
| Network-disabled empty cache | /health 200, /viewer 200, /ready 503; zero objects; non-root |
| Non-root read-only-seed restore | Exact original records restored into a new volume |
| Initial public HTTP checks | 52 passed; 34 served-asset hashes matched |
| Container restart | Ready again; science/cache/guard fingerprint unchanged |
| Linux synthetic request-guard exercise | Passed: unchanged directory revision skips CSV, persistent group reuse, shared 429 stop, expired-data refusal, retained bytes, reviewed recovery without cooldown bypass |
| Pilot, language, diagnostics and saved-places browser suites | All four passed |
| Linux public-copy backup and new-file recovery | Exact science/guard/cache records preserved; optional usage rows reduced from 1 to 0 |
| Recovered service HTTP checks, October 5 | 52 passed |
| Resumed recovered service HTTP checks, October 6 | 52 passed; Docker health healthy |
| Complete browser-process restart | Exact lunar pin coordinates and Earth bookmark preserved in the isolated IndexedDB profile |
| Backend tests, October 5 | 664 passed in 26.61 seconds |
| Shared JavaScript tests, October 5 | 76 passed |
| React tests, October 5 | 9 passed |
| Translation parity, TypeScript, production build | Passed; Vite build 1.75 seconds |
| Final cleanup, October 6 | All seven labelled containers stopped with exit 0; isolated browser stopped; ports 8002/9225 free |

Total: **749 passing unit/regression tests**, three 52-check HTTP runs, four browser
suites and the additional complete-process-restart saved-places check.
The unit suites ran in the Windows development environment; the actual Linux
image was exercised separately as listed. No tests were deleted or weakened.
The existing React main chunk remains 700.83 kB / 192.27 kB gzip; its 500 kB
warning is unchanged. No formatter/linter is configured, and no new registry
vulnerability audit was performed in this packaging-only rehearsal.

Browser scenarios covered Earth/official Mare Tranquillitatis/cached ISS links,
pause/resume, search, approximate-provider provenance, public refresh restrictions,
opt-in initially off, all six languages, Arabic/mobile layouts, source originals,
private drafts, pins/bookmarks and JSON import/export. The Earth screenshot was
inspected. This is not a hardware Moon FPS benchmark, stranger usability study,
host capacity test or public-source permission review.
Usage was enabled only in the disposable consent-test container, not by default.
A single post-browser sample was 68.04 MiB of the 1 GiB limit, not a peak or
capacity estimate.

### Cache and notice identity

The prior public-copy seed contains 60 mixed-source natural objects, 70,580 SATCAT
records and ONE cached ISS OMM, not 70,580 current tracks. Natural-vector epoch
remains 2026-08-03T19:18:11Z; ISS elements remain
2026-09-04T18:55:55.315488Z. Current ISS location remains unavailable outside the
allowed age; propagation at the source epoch passed.

Startup added the two empty tables for catalog update checks and legacy groups.
The science/cache/guard fingerprint including those tables was identical before
and after restart, browser tests, backup, recovery and resumed startup:

3f9706c8c784098e6c76570fb7f387386637259b2eefade717431bcf63b0e150

The original pre-additive-table seed fingerprint was
6ca8e9fcf50146ebf75679ca060c8b9b0aceb69a9e870a7c2ad2c70ebe5abc13.
No source record or epoch was refreshed. The synthetic guard exercise used a
different database and existing Vallado fixtures, not the public test cache.
Browser pins/bookmarks are private and separate from server backups.

The exported notice ZIP SHA-256 is:
aafc3cdf2e1bff1fbb2d7c5b04a9cc26881ff441e4cf780451cfbd384e821193.
Complete originals remain in the image. An inventory is not a legal clearance,
complete SBOM or audit of the separately distributed React client.

### Interrupted attempts and completion

An initial build with network none missed the dependency-install cache and failed
DNS resolution. The documented normal build reused the unchanged cached layer;
no package versions or dependency set changed. The first ad-hoc notice verifier
looked for the archive hash under the wrong field; correcting that helper to the
actual archive_sha256 field verified the export without altering the collector.

The approval reviewer then hit a usage limit before the final browser restart,
cleanup and documentation. On October 6 Docker was stopped and its engine pipe
absent. Starting the installed Desktop engine succeeded; no reinstall/reset was
needed. The recovered test container had exit 255 across that interruption, then
started, passed readiness/HTTP/hash checks and was stopped cleanly with exit 0.
The existing isolated browser profile retained its exact saved coordinates.

Only this run's verified labels/image and browser profile were stopped. The
image, two labelled volumes, stopped containers and ignored evidence are retained;
no global prune occurred. Docker Desktop itself was left running. Nothing was
committed, published, emailed, purchased or deployed.

### Next release gate

**The requested Docker rehearsal is complete.** Another rebuild is warranted
only if the runtime artifact changes or a release commit/platform is selected.
Use the commands in [the runbook](public-pilot.md); do not repeat this exercise
instead of addressing the remaining release decisions.

The next bounded task is owner review of the
[prepared JPL/CelesTrak clarification requests](release/provider-permission-drafts.md),
including an owner-controlled sender/reply address and explicit authorization
before correspondence. Public source-use clearance, legacy stellar provenance,
notice obligations, contact/privacy details, hosting approval and actual-host/
human usability checks remain open. No new visualization feature is required
to close this engineering milestone.

## Shared legacy satellite request safeguards: 2026-10-05

**Completed locally; uncommitted and not deployed.** This closes the remaining
legacy owner-loader request-guard gap identified in the preceding session.
It does not activate satellites publicly, change orbital calculations or resolve
provider publication permissions. The recorded Docker image predates BOTH this
change and the directory-first SATCAT change below.

### Completed

- Routed the existing satellite and track endpoints through a shared persistent
  cache using the same CelesTrak transport, database lease and stopped-state guard
  as SATCAT/OMM. No independent direct fetch remains in the legacy loader.
- Cached six allowlisted group payloads for two hours, with shared two-second GP
  pacing. Restarting, reordering groups or requesting tracks does not bypass
  cooldowns. A failed claimed request stops the shared provider until reviewed
  terminal recovery; recovery does not erase cooldowns.
- Added bounded strict TLE validation before atomic storage. Retained last good
  bytes, but did not return expired groups as fresh after a failed refresh.
  Fresh local groups remain usable when upstream access is stopped.
- Removed per-group ownership downloads: optional nationality now comes only
  from already-cached SATCAT metadata, otherwise it stays unknown.
- Included group bytes in backup fingerprints and exposed bounded group status
  through the existing owner CLI. No destructive database migration.
- Preserved the compiled SGP4 calculation, rendering, controls, default planetary
  provider, languages, source originals, private places and dependencies.

See [guard semantics and recovery](release/catalog-refresh-safety.md) and
[catalog architecture](data/public-artificial-catalog.md).

### Actual validation

| Check | Result |
| --- | --- |
| Baseline full Python suite | 610 passed in 25.27 s |
| Final full Python suite | 664 passed in 29.24 s; 54 additional cases |
| Shared JavaScript tests, 15 files | 76 passed |
| React tests | 9 passed |
| Translation check, TypeScript and production build | Passed; unchanged 700.83 kB / 192.27 kB gzip main chunk; existing 500 kB warning retained |
| Release-asset validation | Passed: 34 assets, five 536-message locale dictionaries and 9,085 lunar features |
| Isolated HTTP suite | 52 checks passed; 34 asset hashes matched; /health, /ready, /viewer and /catalog returned 200; public refresh/legacy routes remained forbidden |
| Satellite browser suite | Passed: pointer toggle, fixture search/focus, metadata/orbit display, visible error/recovery, public restriction and six-language notice |
| Pilot browser suite | Passed: Earth/UTC links, pause/resume, lunar deep link, cached historical ISS, provenance, retained state on error and recovery |
| Language and diagnostics browser suites | Both passed: six languages, Arabic layout, source originals/private drafts and unchanged scientific values |
| Saved-places browser suite | Passed: IndexedDB reload/persistence, pointer pin, bookmarks, import/export, conflicts and denied storage |
| Cache preservation | All ten preexisting public-copy science/request-cache tables identical to seed; new tables empty. Owner copy changed only fixture group/request records |

The Python cases cover transport bounds, malformed input, cache age/clock rollback,
restart/concurrent claims, cross-path stopping, transaction rollback, interrupted
requests, stale workers, deliberate recovery, local ownership, endpoint injection,
unchanged SGP4 results and actual backup/restore of group bytes.

### Isolation and reproduction

No live GP, SATCAT or JPL dataset was downloaded during this slice. Tests used
synthetic transport and separate restored database copies, not the owner's cache.
Public tests ran on loopback 8002, an owner fixture on 8003, and headless Edge
used a separate profile with CDP 9225. The owner fixture prohibited outbound
connections and used old Vallado VANGUARD 1 elements solely for UI interaction.
Its displayed position is NOT a validated current satellite orbit.

The first fixture start used a test clock older than the restored pacing record
and was correctly blocked. The fixture clock was corrected; application
clock-rollback protection was not changed. All browser suites then passed.
The satellite screenshot was inspected. These are automated pointer/DOM checks,
not a new hardware Moon frame-rate benchmark.

Ignored local evidence is in pilot-data/reviews/20261005-legacy-safety/: server
logs, HTTP/browser logs, fixture script, cache comparison and cleanup record.
All temporary servers/browser were stopped, and ports 8002, 8003 and 9225 freed.
Ordinary servers, browser profile, original cache and Docker containers were
untouched.

The complete unit/build commands in the next dated section remain applicable.
The new focused checks are:

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_legacy_satellite_cache.py backend/tests/test_release_checks.py -q
~~~

For scripts/satellite-controls.browser.mjs, use the documented isolated-server
setup in README.md. SSV_SATELLITE_TEST_NAME and SSV_SATELLITE_TEST_ID select the
fixture identity (VANGUARD 1 / 00005 here); defaults remain ISS (ZARYA) / 25544.
Do not query an upstream source merely to test UI interactions.

### Remaining boundary and next step

Two-hour cache age is not orbital-element freshness or positional accuracy.
Legacy TLE coverage, old identifiers and the existing approximate TEME overlay
remain limitations; this slice did not apply the modern OMM path's seven-day
freshness rule to legacy rendering. Independent databases/hosts still do not share
request budgets. Live upstream format/validator checks and source-use approvals,
operator identity, stellar provenance and human pilot QA remain open.

**Next:** rebuild and rehearse the exact Docker release candidate containing both
recent request-safety changes, including restart, backup/recovery and HTTP/browser
checks. Do not treat the previous image as validation of the new backend.

## Update-aware SATCAT refresh: 2026-10-05 UTC / October 4 local

**Backend change validated locally; no deployment, live catalog refresh or provider
correspondence.** The prior Docker rehearsal remains valid for its recorded image,
but that image does not contain this new change. Rebuild/rehearse the eventual
selected release artifact rather than treating an old image as current evidence.

### Completed

- Retained the 12-hour SATCAT attempt limit and added a small directory-first
  adapter. Unchanged/older advertised revisions skip the CSV; changed revisions
  require matching byte count and source modification time before replacement.
- Directory plus optional CSV share the existing persisted SATCAT/GP request
  lease. Error/redirect stopping, restart safety, cooldowns and deliberate
  terminal recovery remain in force. No automatic retry or new scheduler.
- Added one last-successful-check record, separate from real source/ingestion
  timestamps, exposed in the existing status response and owner CLI.
- Included the additive table in backup/restore fingerprints; tested preservation
  and legacy-cache initialization. No destructive schema migration.
- Kept renderer, astronomy algorithms, default provider, source originals,
  translations, private places, dependencies and existing server/cache unchanged.
- Updated request-safety guidance, catalog docs, factsheet and still-UNSENT
  clarification drafts. This engineering work does not clear source-use gates.

### Requests and isolation

The official CelesTrak usage/SATCAT pages and JPL API policy were reread. The web
tool could not read the directory endpoint; one separate bounded, no-redirect,
no-retry schema GET returned HTTP 200 and 106 bytes from satcat/jsonDir.php.
Its entry advertised satcat.csv as 6,757,410 bytes, modified
2026-10-04 04:19:19 UTC. That file was NOT downloaded. No GP record or JPL dataset
was fetched. Full live directory/CSV validator matching remains unverified.

Local evidence is ignored under pilot-data/reviews/20261004-satcat-update/.
The directory attempt/response, Python log, HTTP results, four browser logs and
cache comparison are retained there. Synthetic tests make no upstream requests.

An existing public-copy backup was restored into a NEW cache in that folder.
A temporary public-mode server listened only on 127.0.0.1:8002; headless Edge
used a separate profile and CDP 9225. All ten preexisting science/request-cache
tables remained identical to the backup; the new check table remained empty,
confirming no source refresh through the test server. Optional aggregate usage
was enabled only on that disposable test cache to exercise consent behavior.
Original database, ordinary browser/server and Docker containers were untouched.
Test server/browser were stopped afterward and both temporary ports were freed.

### Actual validation

| Check | Result |
| --- | --- |
| Baseline full Python suite | 562 passed in 24.53 s |
| New focused update-check tests plus existing catalog/guard suites | 98 passed in 3.82 s before adding two final rollback/backup cases |
| Final full Python suite | 610 passed in 25.05 s, including 48 additional cases |
| Shared JavaScript tests, 15 files | 76 passed |
| React search/simulation tests | 9 passed |
| Translation-source check, TypeScript and Vite production build | Passed; existing 700.83 kB / 192.27 kB gzip main chunk and 500 kB warning unchanged |
| Release-asset validation | Passed: 34 assets, five 536-message locale dictionaries, 9,085 lunar features |
| Isolated HTTP suite | 52 checks passed; 34 served-asset hashes match; /health, /ready, /viewer and /catalog returned 200 |
| Pilot browser suite | Passed: UTC link/pause/resume, Earth search, lunar deep link, cached ISS, provenance, public restrictions, error retention/recovery, no JS/CSP failures |
| Language and diagnostic browser suites | Both passed: six languages, Arabic layout, source-original/private-draft retention, unchanged scientific fields |
| Saved-places browser suite | Passed: actual IndexedDB persistence/reload, pointer pin placement, Earth/catalog bookmarks, export/import, conflict and denied-storage behavior |
| Data-preservation comparison | All ten existing server science/request-cache tables unchanged; no source attempt made by the test server |

A test insertion initially misplaced four assertions from the existing JPL backup
test into the new SATCAT backup test. They were restored to the original test;
the full suite then passed. No failing test was removed or weakened.
The Earth screenshot was inspected. Browser scenarios exercise DOM/pointer paths
in isolated headless Edge, not a new hardware Moon frame-rate benchmark.

Reproduce from the project root:

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
node --test scripts/simulation-clock.test.mjs scripts/universal-search.test.mjs scripts/lunar-navigation.test.mjs scripts/catalog-view.test.mjs scripts/share-links.test.mjs scripts/data-status.test.mjs scripts/diagnostics.test.mjs scripts/i18n.test.mjs scripts/i18n-coverage.test.mjs scripts/provenance-copy.test.mjs scripts/translation-loader.test.mjs scripts/translation-review.test.mjs scripts/viewer-viewport.test.mjs scripts/viewport-paths.test.mjs scripts/workspace.test.mjs
pnpm --dir frontend test
pnpm --dir frontend build
$env:PYTHONPATH = "$PWD/backend"
.\backend\.venv\Scripts\python.exe -m app.release_checks
~~~

The HTTP/browser tests require the isolated server/profile described above:
SSV_PILOT_ORIGIN=http://127.0.0.1:8002, then scripts/release-http.test.mjs,
scripts/pilot-browser.test.mjs, scripts/i18n.browser.mjs,
scripts/diagnostics.browser.mjs and scripts/saved-places.browser.mjs with node.
Do not run owner refresh commands just to test the user interface.

### Remaining boundary

The separate legacy owner-mode TLE sample still has an in-memory TTL, not this
shared persistent guard. It remains blocked in public mode. Independent database
copies/hosts do not coordinate request budgets. Source-use clarification, real
operator identity, legacy stellar provenance, chosen-image/host checks and human
pilot QA remain open. No account, paid service, commit or deployment was created.

Next bounded ingestion task: route the remaining legacy owner satellite loader
through persisted, shared request safeguards before considering public activation.

## Provider outreach preparation: 2026-10-04

**Requests finalized for owner review, NOT sent; source-use gate remains open.**
Only documentation changed. The Docker/runtime evidence in the next section
still describes the unchanged application, not a new deployment.

- Re-read scoped READMEs, configuration, provider/request guards, public endpoint
  behavior and owner-mode catalog polling. Preserved existing working-tree changes.
- Rechecked official SSD FAQ/API/contact and CelesTrak usage/format/contact pages.
  Read documentation only; no dataset query, email or contact-form submission.
- Updated both provider drafts to describe actual downstream JSON exposure,
  implemented error guards, remaining refresh limits and initial-vs-future scope.
  Added owner-review requirements and a per-use response-evidence template.
- Added docs/release/provider-use-factsheet.md with public/private boundaries,
  approximate-model limits, current cache coverage and maintainable code references.
- Recorded the SATCAT update-detection gap: its cooldown is not a new-version
  check. Owner visible-page refresh is not described as manual-only. This session
  documents that gap; it does not implement or claim provider acceptance of a fix.
- Linked the review from README.md and updated source-use/catalog-safety notes.

Validation this session: **562 backend tests passed in 23.92 seconds**, without
live provider requests. Documentation links, message subject lengths and scoped
whitespace were checked. Source hash comparison confirmed that no application,
runtime asset, dependency, configuration or test file changed.
No new automated test was needed for this documentation-only change; the
JavaScript suites, production build, HTTP and browser suites were not rerun.
Their separate October 4 Docker-rehearsal results are retained below, not
represented as new tests in this outreach session.

No real sender identity, contact setting, launch date, user count or nonprofit
status was invented. All changes remain uncommitted. Neither request constitutes
permission; responses and any required obligations must be reviewed before
closing a use-specific release gate.

## Current Linux image and recovery rehearsal: 2026-10-04

**Local Docker rehearsal passed. Not a public deployment or release approval.**
The engine blocker below is resolved. The current application, JPL guard and
notice collector were built and exercised together. No application, renderer,
astronomy, dependency, Dockerfile or source-data change was needed in this run.
Only documentation changed; all implementation work remains uncommitted.

### Exact artifact and isolation

- Docker context desktop-linux, engine 29.3.1, Linux amd64; Python 3.12.14.
- Image tag: ssv-rehearsal-20261004-0520:release.
- Image ID returned by docker image inspect:
  sha256:d53e449d9cc8b6430b36a6dac3387172808d4acc2a05585a64b8561add90a393.
- Unchanged pinned base:
  python:3.12-slim@sha256:f77ac9e44ae96ef2c90b8053ea08c31f8be030f824196b0ae4db6d462c84e51f.
- Docker image ls reports 318 MB; shared base/package layers were reused. This
  is not an incremental disk-use measurement or a cold-build download estimate.
- Actual service configuration: UID/GID 10001, read-only root, 1 CPU, 1 GiB RAM,
  128 PID limit, all capabilities dropped, no-new-privileges, 16 MiB /tmp,
  and SQLite temporary files on the dedicated /var/data volume.
- Seeded HTTP service bound only to 127.0.0.1:8002. Notice collection, seed restore
  and empty-cache container ran with network disabled. Loopback binding alone
  does not block outbound traffic; seeded public mode blocked remote refreshes.
- Separate headless Edge profile/CDP 9225; no owner browser profile, live cache,
  normal viewer, Docker tutorial container or sibling project file was changed.

Evidence is retained locally, ignored by Git, under
pilot-data/rehearsals/20261004-0520/: build.log, image/container inspections,
software-notices/, test logs, database verification reports, the public-copy
linux-final-backup.sqlite3 and viewer-earth.png. The image was built from the
current working tree, not a selected release commit. Do not substitute the older
October 1 image or a later rebuild for this exact artifact's evidence.

### Actual-image notice evidence

The network-disabled collector exited 0 with status inventoried and zero issues:
19 Python distributions (18 Linux requirements plus pip), 87 installed Debian
packages, the Python runtime notice and 26 common-license files. It exported
153 files / 1,784,732 original bytes. Every file length and SHA-256, ZIP membership
and ZIP hash were independently verified after export. The 568,006-byte ZIP hash is:

aafc3cdf2e1bff1fbb2d7c5b04a9cc26881ff441e4cf780451cfbd384e821193

Python versions and full package/notice lists are in inventory.json. NumPy's
vendored notices and certifi's original notice were inspected, not replaced with
guessed license labels. All original installed notices remain in the image.
This closes the missing actual-image inventory evidence, not legal review,
data-source publication permission, a complete SBOM or React-distribution notices.
See [scope and repeatable collection](release/software-notices.md).

### Checks actually run

| Check | Result |
| --- | --- |
| Current Docker build / strict copied-package check | Passed; 34 assets / 13,938,755 bytes / 9,085 official lunar features |
| Actual Linux pip check | Passed; no broken requirements |
| Offline empty cache | UID 10001; /health 200, /viewer 200, /ready 503; zero objects |
| Non-root restore from read-only seed mount | Passed; exact original records |
| Seeded /health, /ready, /viewer, /catalog, /about | HTTP 200; Docker health healthy |
| Public HTTP acceptance suite, initial service | 52 passed; all 34 served asset hashes match |
| Container restart | Ready again; science/guard/cache fingerprint unchanged |
| Pilot, i18n, diagnostics, saved-places browser suites | All four passed |
| Linux public-copy backup and restore to NEW file | Passed; exact science/guard/cache records; usage rows 1 to 0 |
| Service started using recovered database | Ready; 52 HTTP checks passed again |
| Backend suite | 562 passed in 24.85 seconds |
| Shared JavaScript suite | 76 passed |
| React suite | 9 passed |
| Translation parity, TypeScript, production build | Passed; Vite build 2.62 seconds |
| Temporary-service cleanup | Five labelled containers exited 0; browser stopped; ports 8002/9225 free |

Total: **647 passing unit/regression tests**, two 52-check HTTP runs and four
browser suites. The backend tests ran in the Windows development environment;
the actual Linux runtime was verified by the container/HTTP/browser checks above.
The React bundle remains 700.83 kB / 192.27 kB gzip, with its existing 500 kB
warning unchanged. No formatter/linter is configured. No new registry security
audit, live astronomy refresh or kernel download ran.

Browser checks covered Earth/official Mare Tranquillitatis/cached ISS share links,
clock pause/resume, search, approximate-provider badge, public-mode restrictions,
opt-in initially off, six languages, Arabic/mobile width, original source text,
dirty drafts, private IndexedDB pins/bookmarks, reload and JSON export/import.
The Earth screenshot was visually inspected. These headless DOM checks are not
stranger usability results, physical pointer QA or a Moon FPS benchmark.
Usage was enabled only on the disposable consent-test container, not by default.
One post-browser sample used 257.6 MiB of the 1 GiB cap; this is not load capacity.

### Cache identity and recovery

The read-only seed was the existing October 1 linux-final-backup.sqlite3. Its
original science-table fingerprint remains:

34b28299fc6a5542f6c01b29577c3c520d8032607a84a925cf129ef2cf38d653

Current startup adds the catalog/JPL guard tables and empty JPL response cache.
Including those tables, the fingerprint before/after restart, browser tests,
backup/restore and recovered-service launch is:

6ca8e9fcf50146ebf75679ca060c8b9b0aceb69a9e870a7c2ad2c70ebe5abc13

Counts remain 60 natural objects, 70,580 catalog records and ONE cached ISS OMM,
not 70,580 current tracks. Natural cache epoch is 2026-08-03T19:18:11Z; ISS epoch
is 2026-09-04T18:55:55.315488Z. ISS propagated at that historical epoch and returned
current position unavailable/null beyond its allowed age. JPL guard stayed ready,
with no attempt/contact configured and zero cached responses or bytes. No source
records were refreshed. Browser places require their own private JSON export;
they are not contained in the server backup.

The initial cleanup shell command had an array-grouping error; label verification
refused its malformed name before stopping anything. Corrected grouping completed
cleanup. No application fix or test suppression was needed. The stopped labelled
containers, two test volumes and image remain as local evidence; no global prune,
Docker reset or deletion of owner data was performed.

### Remaining release gates

Choose/review a release commit, resolve source-use/publication and legacy stellar
provenance questions, finish software-notice review for the chosen distribution,
configure an owner-approved contact/report destination and hosting/alerts, then
perform actual-host and small stranger-cohort QA. Nothing was deployed, purchased,
committed, pushed or submitted to an external provider.

## Release-notice tooling and blocked image rehearsal: 2026-10-03

**Notice collector implemented/tested; current Linux-image verification NOT complete.**
This resumes the next task after the JPL guard below. No renderer, astronomy,
source-data, dependency, Dockerfile, image-base digest or public UI changes.
See [inventory scope and exact collection commands](release/software-notices.md).

### Engine blocker

The local desktop-linux preflight first reported the Docker Linux engine pipe
absent. The installed Docker Desktop CLI accepted start --detach --timeout 60.
Subsequent bounded preflights still timed out after 15 seconds, including the
recorded check at 2026-10-03T22:37:02Z. Desktop/backend processes existed; this is
not proof that the Linux engine is ready. No reset, reinstall, WSL shutdown,
settings change, account, paid service or diagnostic upload was attempted.

No Docker build, new SSV container/volume, actual-image inventory, image restart
test or Linux recovery rehearsal ran. No new image ID/package count is invented.
The owner was asked for Docker Desktop's displayed status/error. The current tool
session did not expose a usable Windows UI automation runtime, so the app window's
contents were not independently observed.

### Changed files

- backend/app/release_notices.py: offline release-only installed-notice collector,
  exact-byte ZIP/JSON evidence, hashes, bounded file/path handling and explicit
  missing-evidence status. No app/database import or network access.
- backend/tests/test_release_notices.py: 21 synthetic tests for metadata/declared
  files, original bytes/hashes, missing evidence, duplicate/empty distributions,
  archive overwrite refusal, path escape rejection, limits and CLI statuses.
- docs/release/software-notices.md: reproducible network-disabled container
  collection, interpretation, safety boundaries, references and the current blocker.
- README.md, backend/README.md, docs/public-pilot.md,
  docs/release/source-use-review-2026-10-02.md and this record: link the tooling
  without closing the actual-image/software-notice release gate.

The collector deliberately says inventoried, not legally compliant. It copies
installed metadata and notice bytes rather than inferring a license or selecting
one for SSV. Unlisted/atypical notices and bundled native-library obligations still
require human review. Linux/Debian execution is pending, not proven by synthetic
Windows tests. No extra Python or JavaScript dependency was introduced.

### Checks actually run

| Check | Result |
| --- | --- |
| Baseline backend suite | 541 passed in 24.55 seconds |
| New collector focused tests | 21 passed in 0.36 seconds |
| Final backend suite | 562 passed in 24.01 seconds |
| Shared JavaScript suite | 76 passed |
| React suite | 9 passed |
| Translation parity, TypeScript and production build | Passed |
| Runtime asset graph | 34 assets / 13,938,755 bytes; existing source-asset hashes |
| Python dependency consistency | pip check passed |
| Isolated Windows public HTTP suite | 52 passed; all 34 served hashes matched |
| /health, /ready, /viewer, /catalog, /about | HTTP 200 on Windows loopback rehearsal |
| Browser pilot/i18n/diagnostics/saved-places suites | All four passed |
| JPL test-cache status | ready; zero cached responses/bytes; no contact or download attempt |
| Original science/catalog tables after browser tests | Exact logical fingerprint unchanged |
| New guide PowerShell syntax | Both examples parsed |
| Scoped whitespace check | Passed |
| Temporary Windows test-process cleanup | Ports 8002 and 9225 verified free |
| Docker build and actual-image notice inventory | BLOCKED; engine timeout, not attempted |

Total: **647 passing unit/regression tests**, plus HTTP/browser checks.
The React bundle remains 700.83 kB / 192.27 kB gzip; its 500 kB warning is unchanged.
No formatter/linter is configured. No new registry security audit or live provider
refresh was run. Reproduction uses the test/build commands in the preceding JPL
record below plus the new focused collector command in its guide.

### Isolated Windows checks are not Linux validation

The existing October 1 seed was restored to a new ignored
pilot-data/reviews/20261003-image-notices/cache.sqlite3. Original source/vector/
catalog/sync tables retain fingerprint
34b28299fc6a5542f6c01b29577c3c520d8032607a84a925cf129ef2cf38d653
when the additive guard/cache tables are excluded. The 60 natural bodies,
70,580 catalog records, one cached ISS OMM and source dates were not refreshed.

Public mode on loopback port 8002, blank JPL contact, the default approximate
provider, test-only usage counts and a separate headless browser profile were used.
Checks cover Earth/lunar/ISS links, clock pause/resume, search, languages, source
originals, dirty drafts, IndexedDB pins/bookmarks and JSON import/export.
The Earth screenshot was inspected. These are automated DOM/headless checks,
not actual-user gestures or physical Moon FPS measurements.

The initial status-command check lacked sandbox write permission for its table
initialization; rerunning it with the required project write permission succeeded.
That was an execution-permission issue, not a test failure or code repair.
The normal viewer/cache/profile was not the rehearsal target or restarted.
Only verified temporary server/browser processes were stopped. Evidence remains
ignored in the project; Docker Desktop was not force-killed or reset.

All changes remain uncommitted. No OneDrive/sibling project files, astronomy raw
assets, private correspondence or existing source records were edited.

**Exactly one next step:** resolve Docker Desktop's Linux-engine startup blocker,
then execute the documented current-image build/notice/recovery rehearsal. Do not
mark this release artifact ready or proceed to deployment on Windows-only evidence.

## JPL owner-refresh guard: 2026-10-03

**Completed the interrupted October 2 ingestion-safety slice; no public deployment.**
The objective remains a safe, maintainable public pilot followed by a small stranger
usability cohort, not additional visualization features. See
[operator guide, sources and limitations](release/jpl-refresh-safety.md).

### Changes across the interrupted slice

- backend/app/services/jpl_api_client.py: shared injected Horizons/SBDB transport;
  application/contact header, exact API signature/version validation, bounded
  responses, no redirects or automatic retries, safe failure diagnostics.
- backend/app/services/jpl_request_store.py: additive SQLite lease/stop across
  both APIs and processes sharing a database; Retry-After/backoff, successful-request
  pacing, original-byte exact-query cache with TTL/count/byte limits.
- backend/app/services/horizons_ephemeris.py and sbdb.py: use the shared client,
  reject invalid epoch/vector/target payloads, remove alternate-day retries.
  Supplemental trails use the existing requested center instead of undefined now.
- backend/app/config.py, __init__.py and main.py: private contact configuration,
  source-defined application version and one shared application client. The version
  does not require installed package metadata, which is absent in the source-copy
  container layout. Approximate/DE440s selection remains unchanged.
- backend/app/pilot_ops.py: guarded natural-object refresh, nonzero first-error
  exit, terminal status and explicitly acknowledged recovery with no hidden request.
- backend/app/backup_verification.py: include JPL guard/cache in fingerprints,
  preserving exact BLOB payloads distinctly from text through backup/restore.
- backend/tests/test_jpl_ingestion.py, test_release_checks.py and
  test_public_pilot.py: offline transport/adapter/CLI/privacy/backup regressions;
  new store correctly isolated in the public-startup test.
- README.md, backend/README.md, deploy.env.example, docs/public-pilot.md,
  docs/release/jpl-refresh-safety.md, catalog-refresh-safety.md,
  source-use-review-2026-10-02.md and this record: configuration, recovery, exact
  results and outstanding release boundaries.

No renderer, camera, clock, default ephemeris model, calculation coefficients,
scientific reference tolerance, language dictionary, dependency or asset changed
in this slice. Successful stored source originals are not rewritten.
Changes remain uncommitted; unrelated prior work is preserved. No account, provider
contact, scheduler, kernel download, deployment or purchase occurred.

### Checks actually run after resuming

| Check | Result |
| --- | --- |
| Pre-slice full Python baseline (October 2) | 482 passed |
| Final full Python suite | 541 passed in 24.82 seconds |
| Focused JPL + release-check suites | 85 passed in 11.39 seconds, included in full count |
| Shared JavaScript unit/regression suite | 76 passed |
| React unit/regression suite | 9 passed |
| Translation asset parity, TypeScript, production build | Passed |
| Runtime asset graph | 34 assets / 13,938,755 bytes; existing Moon hashes unchanged |
| Python dependency consistency | pip check: no broken requirements |
| Isolated public HTTP suite | 52 passed; all 34 served asset hashes matched |
| /health, /ready, /viewer, /catalog, /about | HTTP 200 |
| pilot-browser, i18n, diagnostics, saved-places browser suites | All four passed |
| JPL terminal status before/after browser checks | ready; zero responses/bytes; contact_configured false; download_attempted false |
| Existing science/catalog rows after rehearsal | Exact logical fingerprint unchanged |
| Guide/runbook PowerShell syntax | Nine examples parsed without errors |
| Scoped Git whitespace check | Passed; existing LF/CRLF conversion notices only |
| Temporary server/browser cleanup | Ports 8002 and 9225 verified free |

Total: **626 passing unit/regression tests**, plus the HTTP/browser checks.
The existing React chunk remains 700.83 kB / 192.27 kB gzip and emits its unchanged
500 kB warning. No threshold was raised or hidden. No formatter/linter is configured
in the existing package scripts. No dependency installation, new registry audit,
Linux-image rebuild or actual-host rehearsal was performed for this slice.

Commands from the project root:

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_jpl_ingestion.py backend/tests/test_release_checks.py -q
node --test scripts/simulation-clock.test.mjs scripts/universal-search.test.mjs scripts/lunar-navigation.test.mjs scripts/catalog-view.test.mjs scripts/share-links.test.mjs scripts/data-status.test.mjs scripts/diagnostics.test.mjs scripts/i18n.test.mjs scripts/i18n-coverage.test.mjs scripts/provenance-copy.test.mjs scripts/translation-loader.test.mjs scripts/translation-review.test.mjs scripts/viewer-viewport.test.mjs scripts/viewport-paths.test.mjs scripts/workspace.test.mjs
pnpm --dir frontend test
pnpm --dir frontend build
$env:PYTHONPATH = "$PWD/backend"
.\backend\.venv\Scripts\python.exe -m app.release_checks
.\backend\.venv\Scripts\python.exe -m pip check
~~~

Browser/HTTP checks require an isolated public server/cache at port 8002 and a
fresh headless Edge profile with CDP port 9225, not a personal browser profile:

~~~powershell
$env:SSV_PILOT_ORIGIN = "http://127.0.0.1:8002"
node scripts/release-http.test.mjs
node scripts/pilot-browser.test.mjs
node scripts/i18n.browser.mjs
node scripts/diagnostics.browser.mjs
node scripts/saved-places.browser.mjs
~~~

### Rehearsal boundaries and test isolation

Restored the existing October 1 Linux rehearsal backup into a NEW ignored cache:
pilot-data/reviews/20261003-jpl-guard/cache.sqlite3. Its initial fingerprint was
34b28299fc6a5542f6c01b29577c3c520d8032607a84a925cf129ef2cf38d653.
After startup/browser tests the original scientific tables still had that exact
fingerprint when the newly added guard/cache tables were excluded. All 60 natural
records, 70,580 catalog records, one cached ISS OMM, source epochs and sync history
were unchanged. Including the new tables deliberately changes the full fingerprint.

The early October 2 test run missed the new global store in an existing startup
fixture, so it initialized the empty JPL tables at the default local-cache path.
The fixture was corrected to use its temporary database before final validation.
That initialization was additive, not a remote refresh or vector replacement.
It was not undone by deleting the owner's database. Subsequent live HTTP/browser
checks used only the new rehearsal copy, never the normal running viewer/profile.

The test server used public mode, blank contact, default approximate provider and
test-only optional usage counters. No JPL/CelesTrak source refresh was run.
The cached ISS remains unavailable at current UTC because its elements are old;
inspection at its actual September 4 element epoch still propagates.

Browser checks cover Earth UTC links, pause/resume, search, lunar navigation, ISS
links, all six languages, verbatim source text, dirty drafts, real IndexedDB
pin/bookmark persistence and actual JSON export/import. The Earth screenshot was
visually inspected. These automated DOM/headless checks do not measure physical
Moon FPS or replace human pointer, accessibility or native-speaker review.

Temporary processes were stopped. Their logs, database and isolated browser
artifacts remain ignored inside the project. The normal server was not restarted.

### Remaining gates and exactly one next task

No live-source acceptance or complete source-use clearance is claimed. A real
operator contact, source/publication decisions, legacy stellar provenance,
actual-host operations and human usability review remain necessary. The separate
reference-capture script is not migrated; the existing approximate barycenter
compatibility limitation and stale supplemental-cache limitations are unchanged.

**Next task:** rebuild/rehearse the current Linux release image and inventory its
actual bundled software notices, without deploying or refreshing astronomy data.
The October 1 image is not evidence for the current backend implementation.

## Persistent catalog refresh guard: 2026-10-02

**Local release-safety slice complete; SSV is not publicly deployed.**
The goal remains a stable public pilot and a small usability cohort, not new
visualization scope. [Operator recovery and limitations](release/catalog-refresh-safety.md).

### Changes

- public_catalog_provider.py: exactly HTTP 200, redirects refused, bounded
  diagnostics without echoing remote bodies or private exception text.
- public_catalog_repository.py: one persisted provider guard with atomic claims,
  shared cooldown/pacing checks, first-error stopping, deliberate attempt-specific
  recovery, and transactional rejection of superseded workers' writes.
- public_catalog_service.py: both metadata and GP requests use that guard.
  Cached search/SGP4 remain offline; API status adds refresh_guard.
- pilot_ops.py: stop batches on first failure; add catalog-refresh-status and
  resume-catalog-refresh with required review/no-active-worker acknowledgements.
- backup_verification.py: include the guard in backup/restore fingerprints.
- test_catalog_refresh_safety.py and test_release_checks.py: 37 new regression
  cases, including redirects, status codes, failure/restart/concurrency, empty GP,
  interrupted workers, stale recovery, cache rollback and guard-only fingerprints.
- README, pilot runbook, catalog documentation and source-use review now link the
  implementation and distinguish the closed catalog-safety gap from open gates.

No renderer, camera, astronomical calculation, ephemeris selection, translation
dictionary, dependency or source asset changed. Existing unrelated changes remain.
No commit, deployment, account, provider-permission request or paid service created.

### Checks actually run

| Check | Result |
| --- | --- |
| Baseline Python | 445 passed in 19.61 seconds |
| Final full Python suite | 482 passed in 21.09 seconds |
| Shared JavaScript | 76 passed |
| React | 9 passed |
| Translation parity, TypeScript, production build | Passed |
| Runtime assets | 34 assets / 13,938,755 bytes; same Moon/source asset hashes |
| Python dependency consistency | pip check passed |
| Isolated public HTTP suite | 52 passed; all 34 served asset hashes matched |
| /health, /ready, /viewer, /catalog, /about | HTTP 200 |
| Browser pilot, i18n, diagnostics, saved-places suites | All four passed |
| New terminal status command on restored cache | ready; download_attempted false |
| Temporary-process cleanup | Test ports 8002 and 9225 verified free |

Total: 567 passing unit/regression tests, plus HTTP/browser checks. The existing
700.83 kB React chunk (192.27 kB gzip) still emits the unchanged 500 kB warning.
No warning threshold was hidden or changed. No fresh registry security audit or
new Linux image was run; the earlier image predates these backend changes.

### Rehearsal boundaries

The existing Linux-rehearsal backup was restored to a NEW ignored database under
pilot-data/reviews/20261002-refresh-guard. Its pre-migration fingerprint matched
34b28299fc6a5542f6c01b29577c3c520d8032607a84a925cf129ef2cf38d653.
The new guard table is additive; all 60 natural-object records, 70,580 catalog
records and the one cached ISS OMM retain their source dates. No live dataset was
refreshed. The current ISS position remains unavailable because the cache is old;
inspection at its actual element epoch still propagates successfully.

Browser checks cover Earth UTC links, clock pause/resume, search, lunar navigation,
ISS links, all languages, source originals, dirty drafts and real IndexedDB
pin/bookmark persistence/import/export. The Earth screenshot was inspected.
These automated DOM/headless checks do not measure physical Moon frame rate or
replace actual-user pointer/accessibility/translation review.

The normal server, owner cache and personal browser profile were not the test
environment. The temporary server/browser were stopped; local logs/databases and
browser screenshots stay ignored. No background refresh job was installed.

### Next gate

Harden the owner-only JPL ingestion path with the documented identity/version/
failure policy, using offline tests. Keep source-use permissions, legacy stellar
provenance, image notices, approved hosting, actual-host checks and human cohort
work open. This catalog fix alone does not authorize launch or source refreshes.

## Source-use review and Credits verification: 2026-10-02

**Review recorded; public source-use clearance remains incomplete.**
See [findings and release checklist](release/source-use-review-2026-10-02.md)
and [unsent provider questions](release/provider-permission-drafts.md).
Official source pages were checked; no provider was contacted, no account created
and no astronomical dataset refreshed.

### Changes

- Added the dated inventory: actual source use, item-specific Moon reuse guidance,
  file identities, JPL publication/API-policy questions, CelesTrak redistribution
  and error-handling gaps, stellar-record provenance and software-notice limits.
- Added CDS/SIMBAD, ODbL, NASA Exoplanet Archive and ESA/Gaia/DPAC links to /about
  for existing Alpha Centauri/Proxima data. These links do not settle outstanding
  permissions, publication acknowledgements or database-license obligations.
- Kept source names literal in every language. A bdi element isolates their
  left-to-right text while preserving the parent list's Arabic direction.
- Added an HTTP credit regression and extended the real-browser language test.
- Linked the review from the project, pilot, Moon and artificial-catalog docs.
  Documented the refresh restrictions instead of silently claiming compliance.

No renderer, camera, astronomy, source-adapter behavior, data asset, translation
dictionary, dependency, lockfile or project license changed. Existing unrelated
changes were preserved; changes remain uncommitted.

### Checks actually run

| Check | Result |
| --- | --- |
| Full Python suite after final markup fix | 445 passed in 19.11 seconds |
| Shared JavaScript suite | 76 passed |
| React suite | 9 passed |
| Translation parity, TypeScript, production build | Passed |
| Runtime asset graph | 34 assets, 13,938,755 bytes; unchanged Moon asset hashes |
| Isolated Windows public-server HTTP suite | 52 checks passed; 34 served hashes match |
| /health, /ready, /viewer, /catalog, /about | HTTP 200 |
| pilot-browser, i18n, diagnostics, saved-places | All four passed on final markup |
| Credits desktop and narrow Arabic screenshots | Inspected; list bullet/direction correction rechecked |
| Project whitespace and runbook PowerShell | Passed; six blocks parse |
| New Linux image/notice inventory | Not run successfully: Docker engine pipe absent |

Total: 530 passing unit/regression tests, plus HTTP/browser checks.
The React bundle remains 700.83 kB / 192.27 kB gzip; its 500 kB warning remains.
No new dependency audit was needed/run: versions are unchanged. Installed Windows
license metadata/files were inspected; that does not establish complete Linux
wheel, bundled-library or base-image notice compliance.

Browser checks covered source-name stability in all six languages, RTL layout,
Earth/Mare/ISS links, pause/resume, search, protected originals/drafts,
IndexedDB persistence and export/import, and storage denial. No uncaught SSV
JavaScript error, CSP violation, private-note transmission or report submission
was observed. This is not human language approval or physical Moon FPS testing.

The server used a NEW restored copy of the previous Linux rehearsal backup,
loopback port 8002 and public-mode safeguards. Usage was enabled only on that
disposable copy for the consent-control test. Cache epochs/provider choice stayed
unchanged; no upstream refresh endpoint was enabled. The owner's server/database
and personal browser profile were not used as the test environment.

Logs, screenshots and the disposable database remain ignored/local under
pilot-data/reviews/20261002-source-use; browser test artifacts also use the existing
ignored frontend/node_modules/.cache directories. Temporary Python/Edge processes
were stopped and ports 8002/9225 verified free. No background job was installed.
The previous Linux image is retained but predates this Credits change; it must
not be represented as a build of the updated working tree.

### Next gate

Implement CelesTrak first-error stopping and redirect refusal with explicit operator
recovery, tested without remote downloads. In parallel with later engineering,
the owner must resolve the recorded provider-permission questions before public
deployment. No public cohort, hosting change, purchase or publication occurred.

## Linux container and recovery rehearsal: 2026-10-01

**Actual local Linux packaging, non-root operation, backup, recovery and restart
passed. Not a public deployment or launch approval.** This record was completed
on 2026-10-02 after resuming the interrupted session. Results below come from the
saved October 1 run, not a claim that every check was rerun on October 2.
Older entries retain their original results; their blockers and DE440s-default
descriptions do not describe the current public configuration.

### Release problems fixed

- The first real image exposed a Docker allowlist error: negated directory entries
  admitted unlisted descendants. Its public assets included the raw NASA TIFF and
  USGS ZIP, totaling 281,289,797 bytes. That local image was rejected and removed,
  not published. Local raw sources were not changed or deleted.
- .dockerignore now re-includes files rather than directories. The final image
  has exactly 34 runtime assets totaling 13,938,303 bytes. The build runs
  app.release_checks --strict-package, rejecting symlinks and files outside the
  validated runtime asset graph. Normal developer checks still allow local sources.
- Seven regression tests cover the exact package and accidental raw, private,
  authoring and unused files. Existing packaging assertions now check the strict
  build gate, file-only rules, base digest and SQLite temporary directory.
- A live public-copy backup initially failed with "database or disk is full"
  under the read-only root and 16 MB /tmp allowance. SQLite temporary work now
  uses SQLITE_TMPDIR=/var/data, set in Dockerfile and deploy.env.example.
  The rebuilt image passed backup without an ad-hoc override. The live database
  was not damaged. Disk headroom for temporary work and backups remains required.
- Dockerfile pins the base actually exercised. README.md, backend/README.md and
  docs/public-pilot.md describe the successful local gate and remaining gates.

No renderer, camera, scientific calculation, provider selection, translation
content, dependency version or lockfile was changed in this slice. No Git commit,
remote deployment, account, purchase or astronomy-source refresh occurred.
All implementation/documentation changes are under sol-system-viewer; pre-existing
unrelated changes were preserved.

### Image and runtime evidence

Docker Desktop Linux engine 29.3.1; Linux amd64; Python 3.12.14.
Retained local tag: ssv-rehearsal-20261001-2312:release.

~~~text
Base: python:3.12-slim@sha256:f77ac9e44ae96ef2c90b8053ea08c31f8be030f824196b0ae4db6d462c84e51f
Final image: sha256:28c03dd7c9f7f8d27e6b48cd7bf80331e73adc883eacd69f5b5731d3077f9cb5
~~~

The final image was inspected offline with --network none. Its /app tree contains
the pinned requirements, Python application source and runtime assets, not kernels,
databases, raw Moon downloads, private browser files or dependency directories.
The strict asset check and Linux pip check passed. This is not a base-OS CVE scan.

The seeded service ran as UID/GID 10001 with a dedicated writable Linux volume,
read-only root, 16 MB noexec/nosuid /tmp, all capabilities dropped,
no-new-privileges, one CPU, 1 GiB RAM and a 128-PID limit.
Only 127.0.0.1:8002 was published. Docker health was healthy after recovery/restart.
The final idle sample was 68.73 MiB and 0.11% CPU; it is not peak memory,
concurrent-user capacity, Moon FPS, hosting cost or a load-test result.

An empty-cache container on an internal no-egress network returned /health 200,
/ready 503 and /viewer 200, with public mode on and usage off. This Docker Desktop
version did not publish host ports for the internal-only network; these requests
were made inside the container. Browser testing used the normal Docker bridge.
Localhost binding does not prevent outbound networking.
An initial seeded HTTP attempt raced startup; waiting for readiness resolved it.
The runbook now explicitly requires that wait.

### Recovery and data provenance

A new public-copy seed was made from pilot-data/ssv.sqlite3 and restored into a
new Linux volume without root permissions. A live Linux backup was restored to
a different database path, served with the final image and restarted. A subsequent
backup was exported to Windows and verified read-only. All science fingerprints
matched:

~~~text
34b28299fc6a5542f6c01b29577c3c520d8032607a84a925cf129ef2cf38d653
~~~

Preserved: 60 natural-object records/vectors, two sources, nine sync records,
70,580 catalog records, three catalog-download records and one OMM record.
The source's one usage row was removed only from the public copy. Private browser
pins/bookmarks were never part of the seed. The owner's original cache was not
switched or overwritten.

Natural cache epoch remains 2026-08-03T19:18:11Z. SATCAT source update remains
2026-09-04T20:57:04Z, ingested 2026-09-05T05:30:50.568965Z. ISS retains OMM epoch
2026-09-04T18:55:55.315488Z: propagation worked at that epoch, while the October 1
current state was unavailable with position_km null. Catalog counts do not mean
70,580 available or fresh trajectories.

Public major-body calculations returned nasa-jpl-approximate-offline /
jpl-table-1-mean-elements-1800-2050 with no fallback reason. DE440s was not enabled.
The existing approximate Earth-Moon-barycenter compatibility limitation remains
disclosed; this release rehearsal does not improve astronomical accuracy.

### Final checks

| Check | Result |
| --- | --- |
| Python baseline | 437 passed |
| Python suite including packaging regressions | 444 passed in 19.37 seconds |
| Shared JavaScript regression suite | 76 passed |
| React regression suite | 9 passed |
| Translation parity, TypeScript and production build | Passed |
| Strict final-image asset check | 34 assets, 13,938,303 bytes; five dictionaries, 536 messages each; 9,085 lunar features |
| Final recovered/restarted image HTTP checks | 52 passed; all 34 served-asset SHA-256 hashes match |
| /health, /ready, /viewer, /catalog, /about with seeded cache | HTTP 200 |
| Public refresh and legacy remote-data routes | HTTP 403 |
| Public docs and raw Moon source path | HTTP 404 |
| Untrusted Host | HTTP 400 |
| pilot-browser, i18n, diagnostics, saved-places browser suites | All four passed against final image after restart |
| Frontend dependency audit | No known vulnerabilities reported |
| Pinned Python OSV audit | 19 packages; no findings |
| Linux pip check | No broken requirements |
| Project Git whitespace and runbook PowerShell parsing | Passed; six PowerShell blocks parse |

Total: 529 passing unit/regression tests, plus HTTP and browser checks.
On the October 2 resume, the focused release/backup suite passed again:
25 tests in 7.69 seconds. Whitespace and all six runbook PowerShell blocks were
rechecked successfully; only this report changed during the continuation.
No formatter/linter command is configured. The secondary React bundle remains
700.83 kB / 192.27 kB gzip; the existing 500 kB warning was not hidden or raised.
Dependency audits are point-in-time findings, not security guarantees.

The isolated Edge browser exercised Earth/Mare Tranquillitatis/ISS links,
pause/resume, search, provider disclosure, blocked sync, retained-state recovery,
all six languages, protected source text, dirty drafts and narrow/mobile layouts.
IndexedDB persistence/reload, pin/bookmark import/export, stale-edit conflicts,
atomic rollback and storage denial passed. No private note or bug report was
submitted; no uncaught SSV JavaScript errors or CSP violations were observed.
The optional usage-consent test enabled usage only on the disposable copy;
production defaults remain off. These checks are not native-speaker approval,
physical pointer/hardware Moon testing or an actual-host capacity test.

### Evidence, cleanup and next gate

Logs, manifests and verified backups are ignored/local under
pilot-data/rehearsals/20261001-2312. The retained linux-final-backup.sqlite3 is a
public copy, not a replacement for the owner's database. Browser evidence remains
under frontend/node_modules/.cache. No raw dataset or cache was added to Git.

Only this run's labelled test containers, volumes, internal network and superseded
images were removed. The final image and local evidence were retained; no global
Docker prune was run. Temporary server/browser ports 8002 and 9225 were released.
The owner's Docker tutorial container was left alone. No recurring task or
background SSV rehearsal was left running.

Next: complete the public-pilot source-use, redistribution and attribution review.
Hosting approval, operator contact/alerts, actual-host HTTPS/load/egress checks,
human language/pointer QA and a small stranger cohort remain uncompleted gates.
Do not infer public-release readiness from the successful local Linux rehearsal.

## Container prerequisite and release recheck: 2026-09-29

**Windows recovery and application checks passed. Linux packaging remains blocked.**
This is not a deployment, container-build pass, launch approval or user-cohort study.
The following historical entries retain their original results; their older DE440s
default descriptions do not describe the current public configuration.

### Scope and changes

- Added scripts/check-container-runtime.py: bounded, read-only local Docker context
  and Linux-engine verification. Remote contexts, Windows engines, missing/stalled
  daemons and malformed replies fail clearly. No install/start/pull/build operation.
- Added backend/tests/test_container_runtime.py: 22 safety/error-path tests using
  simulated Docker responses. They are not evidence of actual Linux execution.
- Updated scripts/release-http.test.mjs to require the approximate provider in
  public mode instead of also accepting development-only DE440s.
- Updated stale assertions in scripts/pilot-browser.test.mjs and
  scripts/diagnostics.browser.mjs to require the already implemented approximate
  status and corrected physical-center/barycenter explanation.
- Corrected docs/public-pilot.md and README.md: no public-mode kernel requirement,
  explicit development-only DE440s, guarded local context, read-only seed mount,
  separate non-root Linux volume and remaining release gates.
- No application/provider/renderer/translation data, dependencies, kernels or
  lockfiles changed. No commit, external deployment, account or purchase.

### Actual container blocker

Docker client 29.3.1 is installed and the desktop-linux context is configured.
Starting the existing Docker Desktop installation timed out with "Docker Desktop
is still starting: context deadline exceeded". WSL reports version 2 and the
docker-desktop distribution, but that is not evidence of a healthy engine.

The final bounded probe at 2026-09-29T04:34:22Z failed because the
dockerDesktopLinuxEngine named pipe did not exist. No image was built/pulled,
no container/volume was created, and no tested base digest can yet be pinned.
The owner was asked to inspect Docker Desktop's displayed engine/error status.
No Windows feature, Docker setting or installation was changed.

### Fresh recovery and HTTP evidence

Created a new public-copy backup and restored file from pilot-data/ssv.sqlite3.
Read-only verification and recovery retained the same logical science fingerprint:

~~~text
34b28299fc6a5542f6c01b29577c3c520d8032607a84a925cf129ef2cf38d653
~~~

Both contain 60 natural-object records/vectors, two sources, nine sync records,
70,580 public catalog records, three catalog-download records and one OMM record.
The source's one usage row was removed only from the public copy. No source refresh
occurred. Natural records retain epoch 2026-08-03T19:18:11Z; ISS retains its
2026-09-04T18:55:55.315488Z element epoch.

The restored Windows server was loopback-only on 8002. Its fixed-date calculation
returned nasa-jpl-approximate-offline / jpl-table-1-mean-elements-1800-2050 with no
fallback reason. ISS propagated at its source epoch and correctly had no current
position at the September 29 inspection date. These catalog counts do not imply
70,580 available or fresh orbital states.

### Final validation

| Check | Result |
| --- | --- |
| Python baseline | 415 passed |
| Python suite including new preflight tests | 437 passed in 17.74 seconds |
| Shared JavaScript regression suite | 76 passed |
| React regression suite | 9 passed |
| Translation source/generated parity, TypeScript, production build | Passed |
| Runtime asset preflight | 34 assets, 13,938,303 bytes; five dictionaries of 536 messages; 9,085 lunar features |
| Restored-server HTTP checks | 52 passed; all 34 served-asset SHA-256 hashes match |
| /health, /ready, /viewer, /catalog, /about | HTTP 200 |
| Public refresh / legacy remote-data routes | HTTP 403 |
| Public docs / raw Moon source path | HTTP 404 |
| Untrusted Host | HTTP 400 |
| pilot-browser, i18n, diagnostics, saved-places browser suites | Passed |
| Frontend dependency audit | No known vulnerabilities reported |
| Pinned Python runtime OSV audit | 19 packages; no findings |
| pip check | No broken requirements |
| Project Git whitespace check | Passed; existing Windows line-ending notices |
| Actual Linux image, volume permissions and image-based restore | NOT RUN: engine unavailable |

Total: 522 passing unit/regression tests, plus HTTP and browser checks.
Windows runtime: Python 3.12.14, Node 24.19.0, pnpm 11.19.0.
No formatter/linter command is configured. The secondary React bundle remains
700.83 kB / 192.27 kB gzip; the existing 500 kB warning was neither hidden nor raised.
Dependency audits are point-in-time findings, not security guarantees.

The first pilot/diagnostic browser runs failed on stale test expectations, not
runtime exceptions in SSV: generic "Calculated state" and a superseded About-page
sentence. Correcting those assertions retained, rather than weakened, the actual
scientific disclosures; both suites then passed.

Browser checks covered Earth/Mare/ISS links, clock pause/resume, approximate-provider
status, retained-state failure/recovery, all six languages, original diagnostics,
private drafts, real IndexedDB pin/bookmark persistence and import/export, denied
storage, and no report/note submission. No uncaught SSV JavaScript errors or CSP
violations. Desktop Earth and narrow catalog screenshots were inspected.
These automated DOM/pointer-event checks are not physical-device Moon FPS,
concurrent-user capacity, Linux/browser compatibility or native-speaker review.

Evidence is ignored/local under pilot-data/rehearsals/20260929-002550.
Screenshots and disposable browser data remain under frontend/node_modules/.cache.
Only isolated test processes were closed; the owner's viewer and private browser
data were not changed. No public infrastructure was created.

### Next step

Resolve the existing Docker Desktop Linux-engine startup failure, then complete
the actual isolated Linux build, non-root volume, restart and recovery rehearsal
described in the runbook. Do not advance past this gate on the strength of Windows
tests. Source-use/human-language review, approved hosting/TLS/load/egress checks,
operator alerts/contact and real pointer QA still precede the five-person cohort.

## Release packaging and recovery: 2026-09-19

**Local rehearsal passed; not a deployment or a public-launch approval.**
No renderer, astronomy, time-control or translation-content changes were made.
No accounts, infrastructure purchases, external deployment, Git commit or source
refresh occurred. Existing unrelated changes were preserved.

### Blocker fixed

The Docker context allowlist did not include the on-demand locale JSON directory.
Local language tests alone could not catch this: an image would lack its five
language dictionaries. The allowlist now includes only the generated locale JSON
patterns, and Docker runs `python -m app.release_checks` against copied assets.
The check is read-only and needs neither SQLite nor a kernel/network download.
Exact case checking also catches a class of Windows-to-Linux packaging errors.

### Recovery evidence

- A new public-copy backup and a separate restored file were made from the existing
  cache. Neither command overwrote a file or switched the running service.
- SQLite integrity/foreign-key checks passed. The owner cache, backup and restored
  science records had SHA-256
  `34b28299fc6a5542f6c01b29577c3c520d8032607a84a925cf129ef2cf38d653`.
- Preserved: 60 objects/vectors, two source records, nine sync records,
  70,580 public catalog records, three catalog download records and one OMM record.
  Optional usage totals were removed only from the public copy.
- Cached natural-object epoch: 2026-08-03T19:18:11+00:00. SATCAT source update:
  2026-09-04T20:57:04+00:00; ingestion: 2026-09-05T05:30:50.568965+00:00.
  Recovery intentionally preserved, rather than refreshed, these dates.
- The restored loopback public server used DE440s without fallback for the fixed
  2026-09-01T12:00:00Z major-body calculation. This is separate from the older
  supplemental natural-object cache.
- ISS propagated at its OMM epoch, 2026-09-04T18:55:55.315488+00:00.
  At the current September 19 date it correctly returned unavailable with
  `position_km: null`; one cached OMM does not mean 70,580 usable trajectories.
- Private IndexedDB pins/bookmarks were not part of the server copy. Their
  separate persistence/export/import browser tests passed in an isolated profile.

Evidence files stay local/ignored under
`pilot-data/rehearsals/20260919-133909/`; screenshots are under
`frontend/node_modules/.cache/pilot-verification/`.
The repeatable commands are in [the runbook](public-pilot.md). The new
`scripts/release-http.test.mjs` preserves the HTTP checks for future rehearsals.

### Checks run

| Check | Result |
| --- | --- |
| Python baseline | 88 passed |
| Full Python suite after changes | 106 passed, including 18 new release/recovery tests |
| Shared JavaScript suite | 71 passed |
| React tests | 9 passed |
| TypeScript and production build | Passed |
| Generated translation parity | Passed |
| Runtime asset graph | 34 files, 13,930,265 bytes; five dictionaries with 529 entries each |
| Moon asset preflight | WebP header and 9,085-feature GeoJSON collection passed |
| Restored-server HTTP checks | 52 passed, including SHA-256 equality for all 34 served assets |
| Health/readiness/viewer/catalog/about | HTTP 200 |
| Visitor refresh and legacy remote-data routes | HTTP 403 |
| Docs and raw Moon source path | HTTP 404 |
| Invalid Host | HTTP 400 |
| Browser suites | pilot-browser, i18n, diagnostics and saved-places passed |
| Frontend dependency audit | No known vulnerabilities reported |
| Pinned Python runtime OSV audit | 19 packages, zero reported findings |
| pip check | No broken requirements |
| Git whitespace check | Passed; ordinary existing CRLF conversion notices |
| Linux Docker build/runtime | NOT RUN: desktop-linux engine unavailable |

There are 186 passing unit/regression tests, plus the HTTP/browser checks.
Browser tests exercised Earth/Mare/ISS links, pause/resume, Earth search, source
badges, all six languages, source originals, Arabic layout, private drafts, actual
pin/bookmark persistence/export/import, and safe storage-denial behavior. No
uncaught browser exceptions or CSP violations were reported. Desktop Earth and
390-pixel catalog screenshots were inspected; this is not a hardware pointer,
Moon FPS, load or user-research test.

The secondary React bundle is still 700.44 kB minified (192.14 kB gzip).
Its existing 500 kB warning was not hidden or raised. No dependencies were added.
No formatter/linter command exists in the package scripts. Security audits are
point-in-time checks, not guarantees.

The initial one-off HTTP probe needed two harness corrections: read its UTF-8
report as UTF-8, and send a raw HTTP Host header rather than Node fetch's replaced
header. The application correctly rejected the raw untrusted Host; no application
security setting was relaxed. The reusable smoke script contains that correction.

### Gates still open

1. Linux image build/runtime, non-root volume permissions, pinned tested base-image
   digest and recovery using that actual image. Docker CLI is installed, but no
   Linux engine was reachable during this session.
2. Source-use/redistribution review and actual human language review. Automated
   placeholder/content checks are not native-speaker approval.
3. Approved hosting budget/account, actual-host TLS/security/load/egress tests,
   source-refresh responsibilities, private-data migration guidance, reporting
   contact, failure/billing alerts and owner-selected release commit.
4. Actual pointer/Moon performance QA, then the proposed five-person first-time-user
   cohort. No recruitment or personal-data collection occurred.

Next bounded task: run the Linux-container rehearsal with the restored cache,
including non-root mount permissions and the same HTTP/browser checks. Keep the
100-light-year map, terrain and major visualization additions paused.

## Translation delivery validation: 2026-09-15

This was a bounded loading/caching slice, not a deployment. Full measurements and
methodology: [startup benchmark](performance/startup-loading.md).

- 88 backend, 71 shared JavaScript and 9 React tests passed (168 total).
- TypeScript and production build passed; 500 kB warning unchanged.
- Source-generated translation assets passed the build parity check.
- 24 cold-start samples completed without uncaught page exceptions.
- Ten browser suites passed: lazy-languages, i18n, diagnostics, saved-places,
  react-i18n, react-search, viewer-layout, earth-rendering, pilot-browser and
  satellite-controls. i18n/diagnostics were also run in public-preview mode.
- Verified actual selected-language-only requests, cached reload without a locale
  network request, failed/missing dictionary English fallback, Retry and slow loads.
- Paused epoch, focused UTC input, canvas identity, GPU buffers, private drafts
  and source originals remained intact. Existing full pin/bookmark import/export,
  Earth/Mare/ISS search and 20 display/density transitions passed.
- Earth/Moon clipping probe still has zero missing reference pixels. At deep
  Earth zoom the sampled draw/raster work remained about 0.9-2.0 ms, not a
  hardware frame-rate guarantee.
- Inspected the narrow Arabic React screenshot: no horizontal overflow, readable
  controls, canonical ISS/TEME identity and retained provider information.
- SQLite public-test backup: 60 objects, integrity_check=ok; usage totals removed.
  Public tests used a separate loopback-only 8002 copy, not the owner's cache.
- No dependency, renderer, astronomy algorithm, paid service, deployment or Git
  commit was added. Generated caches/logs/browser profiles remain ignored.
- Human language review remains pending. Three loading/retry messages were
  authored in all five languages, plus two Chinese scalar-speed wording corrections.
  Regenerated review packets contain 529 entries and no invented human approval.

Test harness corrections: wait for real startup readiness rather than counting
late background orbits as language-triggered fetches; select English explicitly
for the saved-places suite instead of inheriting the preceding Arabic test.
No application failures were hidden or safeguards weakened.

Release gates are still open: human language/source-license review, Linux/container
rehearsal and restore, actual-host TLS/security/load/egress checks, owner-selected
release commit, reporting contact and operating/billing alerts. Follow those with
the proposed five-person first-time-user cohort in roadmap.md. No people were
recruited, contact details collected, accounts opened or charges incurred.



## Information/status update: 2026-09-06

- Baseline: 81 backend tests passed before this pass.
- After update: 83 backend, 27 shared JavaScript and eight React tests passed.
- TypeScript and production build passed. Existing 687 KB secondary React
  bundle-size warning remains; no new dependencies were introduced.
- Isolated public-mode Edge checks passed: Earth UTC link, clock pause/resume,
  Earth search, provider badge, coverage counts, simulated calculation failure
  with retained-state warning and recovery, cached ISS link/epoch, official
  Mare Tranquillitatis link, no uncaught JS or CSP errors.
- About/Credits and local report checks passed: required fields, text-safe preview,
  downloaded JSON read back and checked, no network request from report actions,
  and no horizontal overflow at 390 px width.
- This is not an FPS, concurrent-user, physical-pointer or deployment benchmark.
- No public deployment, external account, report recipient or source-refresh
  scheduler was created. The deferred checklist is in product-decisions.md.

The following older record describes the preceding pilot-preparation session.

Local validation on 2026-09-05. No public deployment or accounts created.
All paths changed in this session are inside sol-system-viewer.
Existing uncommitted astronomy/catalog/React work was retained.

## Results

| Check | Result |
| --- | --- |
| Python regression suite | 81 passed |
| Shared JS clock/search/lunar/catalog/share-link tests | 20 passed |
| React search/simulation tests | 8 passed |
| TypeScript + production build | Passed, Vite 6.4.3 |
| pnpm frozen lockfile install | Passed |
| Full frontend dependency audit | Zero known advisories after upgrade |
| Runtime pinned-package OSV audit | 19 packages checked, zero findings |
| pip check | No broken requirements |
| Git diff whitespace check | Passed with normal Windows line-ending settings |
| Isolated Edge public-pilot test | Passed |
| /health, /ready, /viewer, /catalog | HTTP 200 on local pilot |
| Public sync POSTs (natural, catalog, single-orbit) | HTTP 403 |
| Public /docs and raw source asset path | HTTP 404 |
| Untrusted Host | HTTP 400 |
| Real SQLite cache backup | 60 object records, integrity_check=ok |
| Moon label gzip transfer | 1,115,523 bytes versus 9,880,753 uncompressed |
| Linux Docker build | NOT RUN: Linux engine unavailable |

The production build retains its bundle-size warning: roughly 687 KB uncompressed
for the secondary React bundle. The public backend viewer does not ship that bundle.
No formatter/linter command is defined in the existing package scripts.
An artificial core.autocrlf=false diff check reported CRLF as whitespace; the normal
repository-configured check passed. Unrelated files were not reformatted.

Browser checks exercised actual public-mode pages: Earth link and fixed UTC,
pause/resume, Ear search, provider badge, sharing, disabled visitor refresh controls,
ISS catalog link and epoch round-trip, opt-in initially unchecked, mobile catalog
width, official Mare Tranquillitatis link/share ID, no uncaught JS or CSP errors.
Screenshots were inspected and remain in ignored
frontend/node_modules/.cache/pilot-verification.
These are DOM-event tests, not manual hardware pointer/throughput benchmarks.

The first browser run revealed test timing and an actual official-source URL
compatibility problem: the installed USGS data uses HTTP feature links. Stable-ID
extraction now accepts official HTTP and HTTPS URLs. Another run revealed stale
cached modules; unversioned code now revalidates after releases. Final runs passed.
The no-network test initially blocked Skyfield's harmless empty-URL import-time
compatibility probe, causing fallback. The harness was corrected; the live provider
was verified as jpl-development-ephemeris-local / DE440s, with no fallback reason.

## Session files

- backend/app/config.py, main.py: public settings, startup/readiness, optional
  usage endpoint, retained provider routing and public-only compression.
- backend/app/pilot_policy.py: Host-adjacent request policy, shared budgets, CSP,
  error-response protection and source-asset restrictions.
- backend/app/usage.py: optional fixed daily counters and pruning.
- backend/app/pilot_ops.py: owner-only serve, refresh and consistent backup commands.
- backend/app/services/orbit_trail_service.py: public mode omits remote supplements.
- backend/app/services/local_de440_ephemeris_provider.py: fallback messages no longer
  expose the host's kernel path; calculations unchanged.
- backend/app/viewer.py: help/share integration, URL navigation, public controls and
  polling interval. No Moon rendering or camera algorithm replacement.
- public/assets/js/share-links.mjs and pilot-client.mjs: stable IDs/UTC, onboarding,
  optional aggregate consent and clipboard fallback.
- public/assets/catalog/index.html and catalog.mjs: shared catalog entry points and
  host-managed refresh behavior.
- backend/tests/test_public_pilot.py, scripts/share-links.test.mjs and
  scripts/pilot-browser.test.mjs: focused safety, privacy, backup and browser checks.
- scripts/audit-pilot-deps.py: reproducible OSV query of pinned runtime dependencies.
- frontend/package.json and pnpm-lock.yaml: Vite security update to 6.4.3.
- Dockerfile, .dockerignore, deploy.env.example, backend/requirements-pilot.txt:
  deployment candidate and exclusions; not a tested Linux deployment.
- .gitignore: ignored pilot copies/logs/SQLite sidecars.
- README.md, backend/README.md, docs/public-pilot.md and this record:
  operations, costs/approval, limitations, experiments and verification.

## Before release

Run a reviewed Linux image, verify source terms/attribution and real Host/TLS setup,
choose a project-only release commit, measure realistic concurrency/egress, rehearse
restore on that host, and manually test the Moon/ordinary selection on the owner's
browser. Configure host failure/billing notifications. No such external services
were configured by this session.

Use [the runbook](public-pilot.md) for exact commands and the proposed first-cohort
experiments. Registry audits are point-in-time checks, not security guarantees.
