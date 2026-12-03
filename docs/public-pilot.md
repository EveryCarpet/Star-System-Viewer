# Public pilot: launch and maintenance

**Prepared locally, not deployed.** No paid service, account, domain or public
repository was created. Do not expose the ordinary owner-mode server.

## Audit and chosen path

The active product is the backend Canvas/WebGL viewer at /viewer and cached
Earth-object inspector at /catalog. The React/Three.js client remains secondary.
Preserve the existing Moon renderer, search, scientific providers and SQLite cache.
One Python service is the shortest path; a second frontend host or managed database
is unnecessary for this pilot.

Risks found: visitor-triggered source downloads, supplemental remote GETs, automatic
network bootstrap, missing backup/deployment procedures, unstable selection links,
long-lived unversioned JS caches and four vulnerable frontend toolchain advisories.
This session addresses those locally. Vite is now pinned to patched 6.4.3; there is
no renderer migration or new application dependency.

Current Linux amd64 packaging/notices/recovery passed October 5-6, 2026; see the
[validation record](public-pilot-validation.md). Still required: actual-host
load and pointer tests, attribution/redistribution review, an owner-selected release
commit, contact/privacy policy details and host-side operational/billing alerts.
Prior uncommitted work is preserved. Nothing has been committed or published here.

The [2026-10-02 source-use review](release/source-use-review-2026-10-02.md)
documents Moon reuse guidance but leaves public clearance open. JPL requests
publication contact; CelesTrak downstream redistribution scope is unresolved.
The SATCAT/OMM and Horizons/SBDB owner-request safety gaps have now been addressed
with offline tests; this is not source-use permission. Legacy stellar provenance,
notice-obligation review, the separate reference-capture tool and human review remain.
[Clarification drafts](release/provider-permission-drafts.md) are prepared, not sent.
The October 5 image includes the Credits, owner-ingestion guards, notice collector,
directory-first SATCAT checks and persistent legacy-group safeguards. Its rehearsal
finished October 6, including browser-process-restart persistence and cleanup.
The exact image ID is recorded; rebuild and revalidate a changed release artifact,
not merely because another development session starts. Public approval remains open.

## Public mode versus owner mode

The latest information page is `/about`, linked from both public pages. It contains
exposition, sources/credits and a local JSON bug-report exporter. There is no
reporting destination yet: nothing is submitted, and drafts are not persistent.
Tutorial work is deferred. See [the owner's saved checklist](product-decisions.md)
for this decision and the later UI, update-scheduling and personal-workspace work.

SSV_PUBLIC_MODE=1 (also forced by app.pilot_ops serve) enables:

- No startup downloads; /ready returns 503 until a prepared object cache exists.
- Visitor sync POSTs blocked. Legacy satellite/SBDB remote GETs disabled.
- Local major-body trajectories only; supplemental remote trails explicitly skipped.
- Satellites inspected in /catalog using cached OMM, not the legacy mixed-frame layer.
  No public cache-fill endpoint. Missing/old elements can mean no visible position.
- Major-body polling every five seconds while visible. Simulation time remains
  separate; explicit time changes and pause/resume still work immediately.
- Shared process budgets: 600 API calls/minute, four in-flight API calls,
  12 trajectory requests/minute and 120 optional event submissions/minute.
  Busy requests return 429 and Retry-After: 60. Exactly ONE worker/instance.
- Explicit allowed Host names, no wildcard; API documentation disabled.
- Same-origin CSP hashing existing inline viewer JS, no framing, nosniff,
  no-referrer, limited browser permissions. Existing inline CSS remains allowed.
- URL-size limits; raw Moon source files blocked. Gzip responses. Unversioned
  JS/CSS revalidate after releases; Moon WebP/GeoJSON may cache for one hour.
- Launcher connection limits and disabled Uvicorn access logs/proxy-header trust.
- Sanitized server 5xx event/type/status logs, not request URLs or exception text.

This is not a penetration-test certificate, hard spending cap, DDoS defense or
capacity guarantee. Shared budgets can deny service to innocent visitors under
abuse. Static assets can still incur bandwidth charges. Do not market SSV as
operational spacecraft navigation.

## Costs and approval

Candidate: one Render Standard service (1 vCPU / 2 GB), one 2 GB persistent disk,
no autoscaling, no paid telemetry or cloud database. Not purchased.

Research checked 2026-09-05:
- [Render instance pricing comparison](https://render.com/articles/render-vs-railway):
  Standard compute $25/month.
- [Render cost guide](https://render.com/articles/how-much-does-cloud-application-hosting-cost-for-small-businesses):
  disk $0.25/GB/month; over-allowance bandwidth $0.15/GB.
- [Persistent disks](https://render.com/docs/disks): paid service, single instance,
  brief deployment downtime.
- [Free limits](https://render.com/docs/free): sleeping/ephemeral services are not a
  stable durable SQLite host.

Estimated base: **$25.50/month**, before tax, bandwidth/build overages, optional domain
or off-host backups. Use the provided hostname initially. Reserve about $30 for a
low-traffic month, not as a guaranteed cap. An extra 100 GB above the workspace
allowance adds $15. Verify that allowance at checkout: marketing and plan docs can
differ. Billing alerts do not necessarily stop charges.

My estimates, not vendor promises: 2-4 owner-assisted setup/recovery-testing hours,
then 30-60 minutes/week for a small pilot, plus incidents and source-refresh work.
Actual capacity and egress must be measured on the host.

Before infrastructure changes, obtain approval of host, budget/overage tolerance,
source terms and who receives alerts. No account or SSH key is created by this run.

## Local rehearsal (PowerShell from project root)

Use a separate database and loopback port 8002; leave the owner's 8001 instance
alone. The example source below is the existing local pilot cache. If your owner
cache is elsewhere, set that existing path explicitly; never initialize an empty
database and call it a recovery test. Each native-command exit code is checked.

~~~powershell
$env:PYTHONPATH = "$PWD\backend"
$env:SOL_SYSTEM_VIEWER_DB_PATH = "$PWD\pilot-data\ssv.sqlite3"
$rehearsal = "pilot-data/rehearsals/" + (Get-Date -Format "yyyyMMdd-HHmmss")
.\backend\.venv\Scripts\python.exe -m app.release_checks
if ($LASTEXITCODE -ne 0) { throw "Runtime assets failed validation" }
.\backend\.venv\Scripts\python.exe -m app.pilot_ops verify-backup $env:SOL_SYSTEM_VIEWER_DB_PATH
if ($LASTEXITCODE -ne 0) { throw "Source cache failed validation" }
.\backend\.venv\Scripts\python.exe -m app.pilot_ops backup "$rehearsal/backup.sqlite3" --public-copy
if ($LASTEXITCODE -ne 0) { throw "Backup failed" }
.\backend\.venv\Scripts\python.exe -m app.pilot_ops restore "$rehearsal/backup.sqlite3" "$rehearsal/restored.sqlite3"
if ($LASTEXITCODE -ne 0) { throw "Restore failed" }
$env:SOL_SYSTEM_VIEWER_DB_PATH = "$PWD/$rehearsal/restored.sqlite3"
$env:SSV_ALLOWED_HOSTS = "127.0.0.1,localhost"
$env:SSV_USAGE_ENABLED = "0"
.\backend\.venv\Scripts\python.exe -m app.pilot_ops serve --host 127.0.0.1 --port 8002
~~~

Both backup and restore refuse overwrite. The restore compares science-table
contents, including catalog/orbital records and provenance, not just row counts.
It returns `science_records_match: true` without changing service configuration.
`--public-copy` removes usage totals only from the copy. Source epochs remain
unchanged, not magically refreshed. Stop this test server with Ctrl+C when finished.

Open http://127.0.0.1:8002/viewer or /catalog. Examples:
- /viewer?object=earth&at=2026-09-01T12%3A00%3A00Z
- /viewer?lunar=3691&at=2026-09-01T12%3A00%3A00Z
- /catalog?object=25544

UTC links pause the Sol clock; absent UTC means now. Lunar IDs are official Gazetteer
IDs, never array indexes. Catalog IDs support up to 24 decimal digits. Invalid time,
missing features and unknown records show errors. Links preserve selection/time,
not exact camera pose or an immutable data snapshot. A later catalog update can
change the computed result. Localhost links only work on the local machine.

Ordinary owner mode in a NEW PowerShell window remains:
~~~powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
~~~
Do not accidentally reuse a shell with pilot database/public-mode overrides.

## Release sequence (after approval)

1. Review and choose a project-only release commit. Exclude secrets, environments,
   logs, caches, node_modules, raw assets and kernels.
2. Run the local Docker preflight and isolated-container commands below.
   The current Linux amd64 image passed October 5-6, 2026. Repeat for any changed image
   or host; this is not public-release approval or an ARM-platform test.
   The build fails if its copied runtime graph lacks any language dictionary,
   referenced local module, Moon texture or official label file. It checks exact
   path casing, locale content versions/parameters, WebP header and GeoJSON shape.
   Strict image checks also reject files outside that graph, including raw Moon
   sources and unused authoring dictionaries. Source files remain local.
   This is a check of the current literal asset references, not arbitrary JavaScript
   analysis, image decoding, human translation approval or source-license review.
   Python 3.12 runtime versions are in backend/requirements-pilot.txt. Dockerfile
   pins the tested base digest; review and re-test future digest updates.
3. Attach a writable disk at /var/data for non-root UID 10001. Configure from
   deploy.env.example with the actual hostname. Keep one worker, HTTPS proxy only,
   telemetry off unless chosen, no automatic scaling or deploys.
4. Transfer a reviewed public-copy SQLite seed through authenticated host shell/SCP,
   not public upload or Git. No kernel is required or enabled in public mode.
   Disks are unavailable during Render build/pre-deploy jobs. Provision at runtime.
   Initially use /health for platform startup checks; after seeding require /ready.
   Verify volume ownership and recovery as non-root UID 10001.
5. Keep the approximate provider selected. DE440s and shadow selection are
   development-only and rejected in public mode, even if a kernel exists.
   Include prepared NASA WebP and official USGS GeoJSON. Review attribution and
   source terms before publication.
6. Test the real HTTPS hostname: health/readiness, links, blocked sync, narrow
   screens, actual Moon gestures and realistic concurrent traffic. Configure host
   health/failure and billing alerts to an approved operator destination.
7. Rehearse backup and recovery, then invite a small cohort before a broad launch.

[Disk transfer documentation](https://render.com/docs/disks) and
[authenticated shell documentation](https://render.com/docs/ssh).

### Linux-container rehearsal prerequisite

From the project root, check the explicitly selected local context:
~~~powershell
.\backend\.venv\Scripts\python.exe scripts/check-container-runtime.py --context desktop-linux
if ($LASTEXITCODE -ne 0) { throw "Linux engine is unavailable; stop before building" }
~~~

This read-only command has a 15-second limit per Docker call. It rejects remote
contexts and Windows engines, ignores inherited remote-host overrides, and exits
nonzero if only the client is installed. It never installs, starts, pulls or builds
anything. On Linux use the local socket context, commonly --context default.
A successful preflight proves engine availability, not SSV packaging correctness.
If blocked, inspect Docker Desktop's displayed error; do not automatically reinstall
Docker, enable Windows features, reset Docker data or accept a paid service.

The following workflow was exercised locally on Linux amd64, not a public host.
First prepare the verified public-copy backup using the local rehearsal
above, stop that test server to free port 8002, and retain its $rehearsal value.
No paid account is needed. A cold build can require several hundred MB of downloads
and roughly 1-2 GB of local disk; this is a planning estimate, not a measured cost.
The build downloads its base image and pinned Python packages, not astronomy data.

~~~powershell
$seed = (Resolve-Path "$rehearsal/backup.sqlite3" -ErrorAction Stop).Path
$run = "ssv-rehearsal-" + [guid]::NewGuid().ToString("N")
$image = $run + ":local"
$volume = $run + "-data"
docker --context desktop-linux build -t $image .
if ($LASTEXITCODE -ne 0) { throw "Linux image build failed" }
docker --context desktop-linux volume create --label "ssv.rehearsal=$run" $volume
if ($LASTEXITCODE -ne 0) { throw "Test volume creation failed" }
docker --context desktop-linux run --rm --network none --mount "type=volume,source=$volume,target=/var/data" --mount "type=bind,source=$seed,target=/seed.sqlite3,readonly" $image python -m app.pilot_ops restore /seed.sqlite3 /var/data/ssv.sqlite3
if ($LASTEXITCODE -ne 0) { throw "Non-root cache restore failed; do not launch" }
docker --context desktop-linux run --rm --name $run --label "ssv.rehearsal=$run" --read-only --tmpfs /tmp:rw,noexec,nosuid,size=16m --cpus 1 --memory 1g --pids-limit 128 --cap-drop ALL --security-opt no-new-privileges --publish 127.0.0.1:8002:8001 --env SSV_ALLOWED_HOSTS=127.0.0.1,localhost --env SSV_USAGE_ENABLED=0 --mount "type=volume,source=$volume,target=/var/data" $image
if ($LASTEXITCODE -ne 0) { throw "Test container exited unsuccessfully" }
~~~

Only the fresh public seed is mounted read-only during restore. The service gets a
dedicated Linux volume, not the owner's cache, private browser profile or project.
Do not solve a volume-permission failure by running the server as root.
In another terminal, wait until /ready returns 200 before running the HTTP checks
below against port 8002. Container creation alone does not mean HTTP is ready.
Use the normal Docker bridge for this localhost-published rehearsal. This Docker
Desktop version did not publish ports for an internal-only network; the offline
empty-cache check was instead run inside its isolated container. Loopback binding
is not an outbound-network firewall. The separate
browser privacy-checkbox test requires a test-only restart with SSV_USAGE_ENABLED=1;
production remains off by default. Cap values above are rehearsal limits, not a
capacity or spending guarantee.

The image sets SQLITE_TMPDIR=/var/data so Linux SQLite backup/VACUUM work uses
the writable data volume, not the small read-only-root /tmp allowance. A public-copy
backup failed with a 16 MB /tmp before this setting; it passed after the change.
Keep room on the data disk for the live DB, retained backups, restored copy and
temporary work. The seed alone does not describe peak disk use.
See [SQLite temporary-file locations](https://www.sqlite.org/tempfiles.html).

For future image changes, repeat the completed checks: empty volume (/health 200,
/ready 503), container restart persistence, backup/restore with the actual image,
UID 10001 write permissions, and the browser scenarios. Record image ID, base-image
RepoDigest, build output, asset hashes and recovery fingerprint. Pin the verified
base digest only after a successful Linux build; do not invent a digest.
Stop only the named test container. Retain or remove only this run's labelled
volume/image after checking their names; never use docker system prune.

For each new release image, also run the offline
[software-notice inventory](release/software-notices.md). It preserves complete
shipped texts and flags missing evidence instead of treating package license labels
as clearance. On October 5 the actual-image collector exported 153 notice files
with no collection issues; exported hashes and the same image's operational
rehearsal passed. The engine blocker is resolved. This does not close legal,
source-use, actual-host or human-review gates.

## Refresh, backup and recovery

Owner terminal only, with the desired mounted DB environment configured:
**Do not run production refreshes until the source-use and owner-refresh policy
gates above are resolved.** The commands below describe the interface, not approval
to run them unattended. Local backup/verification can continue without upstream access.
~~~text
python -m app.pilot_ops refresh --catalog --orbit 25544
python -m app.pilot_ops refresh --natural-objects
python -m app.pilot_ops backup /var/data/backups/ssv-YYYY-MM-DD.sqlite3
python -m app.pilot_ops verify-backup /var/data/backups/ssv-YYYY-MM-DD.sqlite3
python -m app.pilot_ops restore /var/data/backups/ssv-YYYY-MM-DD.sqlite3 /var/data/ssv-restored.sqlite3
python -m app.pilot_ops usage-report
~~~

Catalog/OMM commands reuse persistent 12-hour SATCAT and two-hour per-object GP
cooldowns. At most 20 chosen orbital IDs per invocation. Natural-object sync uses
existing Horizons ingestion. Do not run either per visitor. No automatic remote
scheduler was installed; refresh cadence and fresh satellite coverage remain an
operator responsibility. Stale/unavailable epochs stay visible.

The SATCAT/OMM refresh path now stops persistently on its first failure and refuses
redirects/non-200 responses. The CLI aborts the remaining object batch. Cached
inspection stays available. Recovery is terminal-only, requires the exact attempt
ID plus explicit review/no-active-worker acknowledgements, and preserves cooldowns.
See [refresh states, scope and exact recovery commands](release/catalog-refresh-safety.md).
The JPL Horizons/SBDB path now has its own shared lease, exact-query response cache,
signature/version checks, configured contact header and persistent failure backoff.
Keep SSV_JPL_CONTACT empty in the public viewer; authorized owner refresh processes
need a real operator-controlled email in their private environment.
See [JPL inspection and recovery commands](release/jpl-refresh-safety.md).
Neither guard resolves downstream redistribution/publication permission.

[CelesTrak usage policy](https://celestrak.org/usage-policy.php): GP is not published
more often than every two hours; SATCAT normally updates once or twice daily.
Public access is not a blanket redistribution/commercial-use license. Review
CelesTrak, NASA/JPL, NASA SVS and USGS terms, preserve attribution and never imply
agency endorsement. See docs/data/public-artificial-catalog.md and moon-assets.md.

Backup uses [SQLite's online backup API](https://docs.python.org/3/library/sqlite3.html#sqlite3.Connection.backup)
plus integrity_check, not a copy of a live
database file. Existing backup files are never overwritten. Keep an encrypted
off-host copy under owner control; this run configures no external backup account.
Choose backup-file retention separately: old backups do not automatically lose
their optional usage totals. Use --public-copy to exclude totals from a backup.

Recovery: stop the service, retain the current DB for investigation, restore a
verified backup to a NEW path, change SOL_SYSTEM_VIEWER_DB_PATH, restart, then
check /ready, counts, epochs and shared links. Reverting code does not revert data.
Do not rely exclusively on volume snapshots for database recovery.

Verification opens the database read-only and never creates/migrates it. Required
science tables, foreign keys, object source/vector/frame/epoch fields, counts and a
deterministic SHA-256 science-record fingerprint are checked. Optional usage totals
are reported separately and excluded from that fingerprint so a public seed can
be compared with its source. File checks do not certify scientific accuracy or
freshness; inspect the reported source epochs. Back up future server tables too,
and extend the fingerprint table list if the science schema grows.

**Private browser data is separate:** server backup/restore does not include,
erase, or move IndexedDB pins/bookmarks. Use Saved places' JSON export/import.
Moving from localhost to a public HTTPS origin creates a different browser store;
export before changing sites and import on the new site. Do not send those private
files to the server as part of a release seed.

## Monitoring and privacy

There is no paid error tracker or automatic alert destination yet. The app logs
sanitized 5xx categories/types; optional client_error totals report uncaught browser
errors without stacks. Host connection logs are separate from disabled Uvicorn
access logs. Review their retention/privacy policy before launch.

Check health/epochs daily, backups and expenditure weekly, dependency advisories
monthly. Configure alerts for repeated 5xx, readiness failure, disk pressure and
unexpected egress using measured host behavior. Ask for voluntary, redacted
reproduction steps/browser version rather than collecting session recordings.

SSV_USAGE_ENABLED defaults off. If enabled, the visitor must opt in under Start
here/privacy. Consent is unchecked by default and resets on reload. DNT/GPC take
precedence. The server also requires SSV-Usage-Consent: 1.

Only event name and UTC day/count are stored. Five fixed event types: viewer_open,
catalog_open, object_selected, share_copied, client_error. No accounts, identity
cookies, fingerprinting, coordinates, searches, object IDs or free text are sent.
Counters are pruned on startup, hourly while running and when reporting; a stopped
server cannot clean up until it restarts. Backups require a separate retention rule.
Repeated client events are throttled to one per type per ten seconds.

These opt-in, incomplete, spoofable counts are NOT unique users, funnels, retention,
session durations or payments. Share counts include displaying a link when clipboard
copy is unavailable; they do not prove someone else opened it. Opt-out stops future
events but cannot remove one person's unidentified contribution from an aggregate.
No public dashboard exposes totals.

## Astronomy and display limits

No astronomy algorithm was changed. Public mode uses the offline NASA/JPL Table 1
mean-element approximation for 1800-2050, evaluated using the documented UTC-based
Julian-date approximation, not an asserted TDB conversion. Scientific output is
heliocentric J2000 ecliptic, in kilometers. Its viewer-facing Earth compatibility
alias remains the Earth-Moon barycenter; the metadata discloses that limitation.
The Moon and supplemental cached records retain their stated display/epoch limits.

Development-only DE440s uses two-part TDB after UTC conversion, and returns supported
physical centers only. Compact-kernel system barycenters are never relabeled as
physical outer planets; unsupported requests trigger explicit whole-snapshot
approximate fallback. See [provider selection](astronomy/provider-selection.md).
Bodies/markers are visually enlarged.
SGP4 catalog inspection remains Earth-centered TEME, not a false heliocentric point.

The Moon remains a spherical surface with official imagery/labels, not DEM terrain
or correct libration. This slice does not change its pixel loop or camera math.
A headless/software browser is not a hardware frame-rate benchmark. Actual pointer
and Moon performance testing is still a launch gate.

## Validation

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
.\backend\.venv\Scripts\python.exe -m app.release_checks
node scripts/build-translations.mjs --check
node --test scripts/simulation-clock.test.mjs scripts/universal-search.test.mjs scripts/lunar-navigation.test.mjs scripts/catalog-view.test.mjs scripts/share-links.test.mjs
pnpm --dir frontend test
pnpm --dir frontend build
pnpm --dir frontend audit
.\backend\.venv\Scripts\python.exe scripts/audit-pilot-deps.py
.\backend\.venv\Scripts\python.exe -m pip check
curl.exe -f http://127.0.0.1:8002/health
curl.exe -f http://127.0.0.1:8002/ready
curl.exe -f http://127.0.0.1:8002/viewer
$env:SSV_PILOT_ORIGIN = "http://127.0.0.1:8002"
node scripts/release-http.test.mjs
~~~

OSV auditing sends only pinned package names/versions and needs network access.
Scientific regression tests do not. Neither registry audit guarantees security.

The HTTP rehearsal accepts only a loopback origin and confirms public mode before
testing blocked refresh routes. It compares every served runtime asset with local
SHA-256 hashes, checks headers/Host rejection, reports the actual ephemeris provider,
and requires a prepared ISS cache to test historical propagation and stale-data
refusal. It never downloads replacement orbital data. Set `SSV_RELEASE_PYTHON`
only if your backend interpreter is not at the documented `backend/.venv` path.

Browser test requires the isolated pilot on 8002 with a prepared catalog/ISS cache and
SSV_USAGE_ENABLED=1 for the test checkbox. Use an isolated Edge profile:
~~~powershell
$profile = "$PWD\frontend\node_modules\.cache\pilot-browser"
$env:SSV_PILOT_ORIGIN = "http://127.0.0.1:8002"
Start-Process -FilePath "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" -WindowStyle Hidden -ArgumentList @("--headless=new", "--no-first-run", "--remote-debugging-port=9225", "--remote-allow-origins=http://127.0.0.1:9225", ('--user-data-dir="'+$profile+'"'), "about:blank")
node scripts/pilot-browser.test.mjs
~~~
Keep debugging loopback-only and stop the isolated browser afterward. This script
uses DOM events, not physical gestures. Screenshots are under ignored node_modules.

Manual before launch: Earth UTC link opens paused; resume/pause; search Ear;
ordinary selection does not recenter; find/share Mare Tranquillitatis; pan/rotate/
arrow-navigate the textured Moon; inspect/share ISS at element epoch; check missing
positions never gain markers; test narrow screens and host-managed refresh controls.

## Experiments after launch

No strangers were recruited or payments collected this session. Proposed experiments:

1. Start with the five consenting adult first-time users described in
   [the roadmap](roadmap.md), recruited only through permitted channels after gates
   pass. Observe task completion, time and confusion without a guided tutorial.
   As a provisional decision rule, aim for four of five to find and share an object
   within five minutes and explain a source/epoch caveat; address repeated blockers
   before expanding recruitment. Five people identify problems, not market size.
2. Follow up after seven days using voluntarily supplied contact details stored
   separately from telemetry. Ask whether they returned for a real task, what tool
   they would otherwise use, and what was missing. Concrete returns matter more
   than anonymous page counts.
3. Interview the group showing repeat use. Explore hypothetical offers such as a
   $5/month educator workspace or $15 curated lesson, explicitly as experiment
   prices, not market estimates. Seek a scheduled paid-pilot discussion before
   building billing. No checkout, payment collection or capability promises without
   a separate approved task.

Review after two weeks. Continue on observed repeat use or concrete purchase
interest; otherwise narrow the audience/problem rather than add visualization scope.
Completed engineering slice: [CelesTrak first-error stopping, redirect refusal and
deliberate operator recovery](release/catalog-refresh-safety.md), retaining the last good cache. Public
redistribution/permission and other release gates remain open; do not deploy or
recruit the cohort on the strength of the local container checks alone.
