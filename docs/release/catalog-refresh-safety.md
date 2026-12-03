# CelesTrak catalog refresh safety

Implemented 2026-10-02 for the public SATCAT/OMM cache and owner refresh CLI.
Update-aware SATCAT checks added October 4 local / 2026-10-05 UTC.
Legacy owner satellite groups joined the same guard on 2026-10-05.
This is a release-readiness fix, not deployment permission or a new visualization.
It makes no source-data download during tests.

## Why

[CelesTrak's usage policy](https://celestrak.org/usage-policy.php) requires
machine clients to stop and report non-200 responses for human investigation,
including redirects. Per-object cooldowns alone do not satisfy that requirement:
a batch could otherwise fail on one object and immediately fetch the next.

## Behavior

- The adapter accepts exactly HTTP 200. It refuses automatic redirects and never
  reads error bodies or records redirect destinations. HTTP status is retained.
- Network errors, malformed/oversize responses, invalid source data and local
  ingestion failures also stop this provider conservatively.
- A valid HTTP-200 empty GP result still means no public elements. It is cached
  as absent, not a failure or an invented position.
- SATCAT's 12-hour and each GP object's two-hour cooldowns remain. Distinct GP
  requests have a two-second pacing guard. Recovery does not erase cooldowns.
- A due SATCAT attempt first checks the small CelesTrak directory. A populated
  cache with the same or newer source modification time skips the CSV download.
  The 12-hour attempt limit applies to the directory too, stricter than its
  once-per-hour policy ceiling. GP's per-object policy is unchanged.
- One SQLite guard serializes requests across services/processes using the SAME
  database. Claim, pacing and cooldown writes are atomic before network I/O.
- On the first failure the CLI exits nonzero without requesting the next object.
  An already stopped/in-progress guard also prevents network access on reruns.
- Cache replacement and successful lease completion are one transaction. A failed
  or superseded worker cannot replace good records or clear a newer stop.
- Search, cached inspection and local SGP4 evaluation remain available. A
  download stop does not make stale orbital elements scientifically current:
  the existing epoch warnings and seven-day display cutoff still apply.

## Update-aware SATCAT refresh

The fixed directory endpoint is
[CelesTrak's SATCAT JSON directory](https://celestrak.org/satcat/jsonDir.php).
The adapter accepts one exact satcat.csv entry with FILE_NAME, integer FILE_SIZE
and FILE_MTIME in explicit YYYY-MM-DD HH:MM:SS UTC format. The response is capped
at 64 KiB / 128 entries; duplicate fields, ambiguous timestamps and unreasonable
file sizes are rejected. Advertised URLs/paths never control the download target.

One persisted lease covers the directory and optional fixed-URL CSV request.
An unchanged or older advertised revision leaves all catalog/OMM records,
source epochs and ingestion times untouched. An older directory is reported as
upstream_older rather than rolling back the catalog. Empty caches and legacy
caches without known source modification times require a verified download;
legacy caches with a known timestamp and records can skip without re-ingestion.

For a newer revision, downloaded byte count and HTTP Last-Modified must match
the directory before parsing and atomic replacement. This is consistency checking,
not cryptographic authentication. A publisher race, missing validator, wrong
length, invalid directory/CSV or non-200 response stops further requests, retaining
the last good cache. There is no second attempt, fallback full download, redirect
or conditional-GET/304 path. Investigate rather than repeatedly clearing the guard.
Revision identity currently relies on the provider's modification timestamp:
same-time content changes cannot be detected without downloading the file.

The additive public_catalog_update_check table holds one bounded SATCAT record:
checked_at_utc, advertised_updated_at_utc, advertised_size_bytes and outcome
(updated / unchanged / upstream_older). It records the last successful check;
failures remain in refresh_guard and catalog_download. Status API and owner CLI
expose it as catalog_update_check. Checking is not ingestion: no freshness claim
is manufactured by changing ingested_at_utc.

Initialization adds this table without altering old records. Backup/restore and
logical fingerprinting include it. Initializing a pre-change backup adds an empty
table and changes the full fingerprint, not the scientific vectors. Restore
verification compares like-for-like databases before application initialization.

## Legacy owner satellite groups

The existing owner-only overlay now receives an injected LegacySatelliteCache.
There are no direct urlopen calls or group ownership downloads in satellite_layer.py.
It uses the same CelesTrak adapter, repository and provider-wide guard as SATCAT
and selected OMM. Public mode still rejects both legacy satellite endpoints.

- Each of the six existing groups has a stable gp:group:NAME cache key. Changing
  group order, requested output count, endpoint or process does not force another
  download. Minimum attempts remain two hours per group, including failures.
- Requests share the existing gp-pacing budget with individual OMM requests.
  Between group requests the caller can wait once, at most two seconds, before
  claiming the next request. This is local pacing, not a retry after a source error.
- One failure aborts the remaining batch and stops SATCAT, OMM and group downloads
  for the shared database. Interruptions remain in_progress until reviewed.
  Existing terminal status/recovery commands apply; recovery does not reset budgets.
- Validated original response bytes persist in legacy_satellite_groups. Six fixed
  keys, a 4 MiB per-group cap and at most 20,000 named TLE records per payload bound
  storage. Named records, field structure, matching identifiers, checksums and
  orbital numeric fields are checked using the already-installed SGP4 package.
  Empty/malformed groups are conservatively stopped for review, not partly accepted.
- Cached bytes younger than two hours can be used offline or while the guard is
  stopped. Older bytes are retained for investigation, but not silently returned
  as current after a failed/blocked refresh. The viewer keeps its existing error
  behavior. Cache age is measured from ingestion, NOT the source's orbital epoch.
- Ownership now comes only from matching rows in the existing local SATCAT cache.
  No ownership record means unknown, not a guessed nationality or a hidden network
  request. The sample works without a SATCAT cache, but its owner fields are absent.
- Round-robin groups, deduplication, output caps, legacy object IDs, TEME vectors,
  compiled SGP4 propagation and trajectory sampling retain their existing behavior.
  No renderer, camera or natural-body ephemeris change is included.

catalog-refresh-status now also lists legacy_groups with attempt, next-allowed,
source modification and ingestion times. The group table and request state are
included in backup/restore fingerprints. A pre-change backup gains an empty table
on initialization; that schema addition changes the full fingerprint, not its
existing astronomical records. No old table is rewritten or dropped.

This is a compatibility safety fix, not migration of the overlay to modern OMM.
The legacy TLE format cannot represent the full modern catalog; the newer /catalog
OMM path remains the broad-catalog interface. Its seven-day propagation cutoff is
NOT retroactively added to the legacy overlay. The legacy element age, uncertainty
and mixed-frame display limitations remain; a recently downloaded TLE is not proof
of a precise current trajectory. Missing Last-Modified remains null.

## State and diagnostics

The new public_catalog_refresh_guard table stores one bounded record for
celestrak-public, not an expanding request log:

| State | Meaning |
| --- | --- |
| ready | Requests may run only when their cooldowns permit |
| in_progress | A worker owns the request, or it was interrupted |
| stopped | A request/ingestion failed; operator investigation required |

Metadata includes attempt_id, resource, changed_at_utc, reason, failure_code
and nullable http_status. Fresh failures use fixed diagnostic categories rather
than echoing exception text/remote HTML/private paths. Resource source URLs and
ingestion epochs retain their existing separate meanings.

The existing status and sync responses gain a refresh_guard member without
removing prior fields. No HTTP recovery endpoint exists. Public mode continues
to block refresh POSTs and legacy live-source GETs. Owner status/recovery output
is English; this slice does not claim newly human-reviewed translations.

Initialization adds the table without replacing scientific records. A legacy
cache with an unresolved download error starts stopped, requiring review.
An interrupted request never expires into an automatic retry.
Backup/restore includes the guard; its content is included in the logical cache
fingerprint. This adds to the fingerprint after an old backup is first initialized;
it does not mean the scientific vectors changed.

## Operator recovery

These commands do NOT download anything. Run from the repository root in
PowerShell, with SOL_SYSTEM_VIEWER_DB_PATH pointing at the intended cache.
Status initializes missing catalog/guard tables; it is not a read-only backup
inspection tool. Use verify-backup when read-only inspection is required.

~~~powershell
$env:PYTHONPATH = "$PWD/backend"
.\backend\.venv\Scripts\python.exe -m app.pilot_ops catalog-refresh-status
~~~

1. Inspect resource, HTTP status/failure category and attempt_id. Investigate the
   policy, URL, service status, network or local data problem. Do not use automatic
   probes or repeatedly clear the guard to test whether upstream has recovered.
2. Stop all catalog refresh workers for this database. This includes an owner-mode
   server that might still have an in-flight request. An in_progress state alone
   does not prove a crash. Never clear it while a worker might still be downloading.
3. Retain a backup if investigating corruption. After resolving the cause, use
   the exact attempt_id printed above and explicitly acknowledge both checks:

~~~powershell
.\backend\.venv\Scripts\python.exe -m app.pilot_ops resume-catalog-refresh --attempt-id "REPLACE_WITH_REVIEWED_ATTEMPT_ID" --acknowledge-source-review --confirm-no-active-refresh
~~~

Recovery only changes the guard to ready. It does not retry, erase resource
cooldowns/errors, change the clock or start a scheduler. A stale attempt ID fails.
The next separately authorized, due refresh can succeed and clear its old error.
Until then an old per-resource error remains visible even though the operator
has released the guard. A CLI batch stops rather than skipping past such an error.

## Scope and remaining limits

- The guard applies to SATCAT, selected OMM and legacy TLE groups, not every provider
  in SSV. The separate [JPL owner-ingestion guard](jpl-refresh-safety.md) was
  completed in the October 3 follow-up, without changing this CelesTrak path.
- The legacy owner-mode capped TLE sample now shares this guard, but stays disabled
  in public mode. Request safety alone does not authorize its public activation.
- Different database copies/hosts have independent guards. This is a single-host,
  shared-cache deployment design, not coordination across an arbitrary fleet.
- The October 4 update-detection gap is now addressed by the tested directory-first
  path above. This is not authorization for unattended production refresh.
  Public mode still disables the owner catalog page's automatic due-refresh
  behavior. See the [provider-use factsheet](provider-use-factsheet.md).
- A restored pre-guard backup with no recorded error cannot reveal failures that
  happened afterward. Backups cannot replace operator incident records.
- No remote provider was contacted for permission, no live satellite data was
  refreshed, and no infrastructure or paid service was created. One bounded
  directory-only GET returned HTTP 200 / 106 bytes during schema inspection;
  no full CSV or GP record was fetched. Full live directory-to-CSV consistency
  has not been verified; automated tests use synthetic matching/mismatched files.
- Redistribution permissions, legacy stellar provenance, live-source verification,
  image notices, actual-host rehearsal and human usability QA remain release gates.

## Verification

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_catalog_update_checks.py backend/tests/test_catalog_refresh_safety.py backend/tests/test_public_catalog.py backend/tests/test_release_checks.py -q
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_legacy_satellite_cache.py -q
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
~~~

Tests run urllib's real redirect/status chain against an in-memory HTTPS handler,
not the public internet. They cover non-200 responses, cache preservation, shared
claims, restart/interruption, recovery fencing, cooldowns, CLI early exits,
no recovery HTTP endpoint and exact guard preservation through backup/restore.
Update-check tests also cover unchanged/new/older revisions, legacy/empty caches,
directory limits, CSV mismatch, unchanged-check transaction rollback, shared
directory/CSV leases, restart, clock rollback and last-check backup fingerprints.
Legacy tests cover per-group reuse across reordered/subset requests, restart,
shared GP pacing, errors crossing between all three paths, strict payload bounds,
transaction rollback, interrupted/stale workers, local-only ownership, identical
SGP4 arithmetic, unchanged routes/public blocks, and exact blob/guard backup.
See [session validation](../public-pilot-validation.md) for checks actually run.
