# JPL owner-refresh safety

Implemented October 2-3, 2026. This is an ingestion-safety change, not an astronomy
accuracy upgrade, a source-use permission grant or a public deployment.
The approximate/DE440s selection, renderer, clock, camera and source originals
are unchanged. No live astronomy dataset was fetched to validate this work.

## Source boundary

The owner-side Horizons snapshot/trail adapter and SBDB metadata adapter now use
one injected JplJsonClient. JplApiClient owns outbound identity, validation and
caching; JplRequestStore owns the persistent SQLite request guard and cache.
The server and owner CLI construct these with the same configured database.
No browser calls either JPL service directly.

Official references reviewed on October 2:

- [SSD API fair-use policy](https://ssd-api.jpl.nasa.gov/doc/): identify the
  application/contact, serialize requests, cache, handle errors and check versions.
- [Horizons API](https://ssd-api.jpl.nasa.gov/doc/horizons.html): expected signature
  source NASA/JPL Horizons API, interface version 1.3.
- [SBDB API](https://ssd-api.jpl.nasa.gov/doc/sbdb.html): expected signature source
  NASA/JPL Small-Body Database (SBDB) API, interface version 1.3.

These are API format versions, not planetary kernel versions or proof of the
underlying scientific model. Source-use/publication questions remain in the
[release review](source-use-review-2026-10-02.md). A guarded backend cache does not
by itself establish permission to publish source-derived data.

## Request and cache behavior

- Only the two fixed HTTPS endpoints are accepted. Exactly HTTP 200 is required.
  Redirects are refused rather than followed, including redirects to the same host.
- An application/version/contact User-Agent is sent. No automatic retries, alternate
  Horizons day query, scheduler or error-triggered request for the next object.
- A shared SQLite lease permits one in-flight request across both APIs and all
  workers using the SAME database. There is one second of pacing after success.
- The first network, status, signature, payload or ingestion failure stops remote
  JPL work persistently. Restarting the app does not reset that stop.
- Retry-After seconds and HTTP dates are respected. Failure backoff is at least
  15 minutes and survives operator recovery. Waiting alone does not clear a stop.
- A crashed/interrupted lease remains in_progress until reviewed recovery; there
  is no automatic stale-lease retry. Superseded workers cannot commit responses.
- Read size is capped at 2 MiB. The socket timeout is 45 seconds; it is not a
  guaranteed end-to-end deadline for an entire response or snapshot batch.
- JSON must be an object with the exact expected signature/version. Error and
  ambiguous-result payloads fail even when HTTP status is 200. Non-finite JSON
  numbers are rejected. Domain parsing also succeeds before data enters the cache.
- Successful original JSON bytes are cached for the exact endpoint, canonical
  parameters and API version. Different targets/epochs do not share answers.
  TTL is 24 hours; at most 128 entries / 16 MiB of payload are retained, oldest first.
  These are application safety choices, NOT an upstream cadence or accuracy claim.
  SQLite file size can remain above its retained payload size after eviction.
- Fresh, valid exact-query cache hits work without a configured contact, including
  while remote access is stopped. Expired or invalid raw entries are not silently
  returned as new results. Invalid cache validation fails without a network retry.
- The last successful science snapshot remains intact if a refresh batch fails.
  Prior successful raw responses may remain cached, but partial scientific batches
  do not replace the complete snapshot or advance its successful-sync timestamp.

Horizons keeps its existing Sun-centered ecliptic J2000/ICRF geometric KM-S
requests and explicit UT epochs. Single-epoch replies must match the requested
second. Non-finite vectors, unrecognized dates, B.C. dates and explicit TDB/TT
timestamps are rejected rather than given invented UTC timestamps. This does not
implement a new timescale model or independently authenticate all response headers.
Supplemental trails still use their existing whole-calendar-day sampling windows.
The previously undefined supplemental-trail center variable now uses the requested
center; sampling algorithms and renderer transforms are unchanged.

SBDB must return the requested unambiguous designation and an SPK identifier.
Physical-parameter fields remain source text; this layer does not invent missing
values or replace the existing source records/badges.

## Contact configuration

SSV_JPL_CONTACT is empty by default. Supply an operator-controlled email only in
the private environment of an authorized owner refresh process. It is used in the
outbound User-Agent, not returned in public app configuration, owner status output,
Settings repr or stored request metadata. Do not commit real contact details.

Blank values, obvious example domains and header-injection text are rejected before
network I/O. Syntax checks cannot prove an address is deliverable or controlled by
the operator. No address has been invented/configured and no provider was contacted.

An existing cache and local simulation need no contact. With an empty owner cache,
startup cannot bootstrap a new remote snapshot until configuration/source-use
decisions are resolved. Public mode still never bootstraps remotely; an unseeded
public server is healthy but not ready. Keep public runtime contact empty.

## Inspection and recovery

From the repository root in PowerShell, with SOL_SYSTEM_VIEWER_DB_PATH already set
to the intended cache:

~~~powershell
$env:PYTHONPATH = "$PWD/backend"
.\backend\.venv\Scripts\python.exe -m app.pilot_ops jpl-refresh-status
~~~

This command makes no network request. It initializes missing guard/cache tables,
so it is NOT a read-only backup inspection command. Use verify-backup for that.
Output includes ready/in_progress/stopped, attempt ID, API, safe failure category,
HTTP status, UTC backoff/pacing boundaries and cache count/bytes. It reports whether
contact syntax is configured without printing the address.

For a stopped or interrupted request:

1. Inspect the recorded API, failure category, status and attempt ID. Investigate
   the service policy/version, network or data issue. Do not repeatedly clear the
   guard to probe upstream.
2. Stop ALL refresh workers sharing this database, including owner-mode servers.
   An in_progress row alone is not evidence that its worker has died.
3. Retain a backup before corruption investigations. Once the cause is understood,
   explicitly acknowledge source review and that workers are stopped:

~~~powershell
.\backend\.venv\Scripts\python.exe -m app.pilot_ops resume-jpl-refresh --attempt-id "REPLACE_WITH_REVIEWED_ATTEMPT_ID" --acknowledge-source-review --confirm-no-active-refresh
~~~

Recovery sends no request. It only releases the exact reviewed attempt and keeps
Retry-After/backoff and pacing. An old attempt ID fails; a ready guard needs no
recovery. There is no HTTP recovery endpoint. A separately authorized later refresh
must still satisfy backoff, valid contact configuration and source-use requirements.

The existing explicit download command remains:

~~~text
python -m app.pilot_ops refresh --natural-objects
~~~

This is documentation of an interface, not permission to refresh production data.
It exits nonzero on a failed natural-object batch before any later catalog/orbit
step in that invocation. It does not fetch SBDB metadata as part of that batch.

## Storage, backup and limits

Two additive tables, jpl_request_guard and jpl_response_cache, live in the configured
science-cache database. They do not rewrite previous vectors, names or source dates.
There is one guard row, not an unbounded request log. Fixed safe diagnostics omit
remote error bodies, request URLs, redirect locations and raw exception text.
Successful original source responses remain private to the cache, not public assets.

Backup/restore retains the guard and exact BLOB bytes. Both tables participate in
the logical backup fingerprint. Initializing an older backup changes that fingerprint
by adding tables; compare scientific tables separately when assessing that migration.
Browser pins, bookmarks, drafts and language caches remain separate and untouched.

Limits:

- Different database copies/hosts do not coordinate. Use the single shared-cache
  deployment design, not independently refreshing replicas.
- The manual reference-capture script scripts/capture-de440-horizons-reference.py
  is NOT migrated. Do not use it as production ingestion or run it concurrently
  with the guarded refresh path. Scientific fixtures/tolerances are unchanged.
- The separate legacy TLE sample is outside this JPL guard and remains blocked in
  public mode. CelesTrak SATCAT/OMM has its own documented guard.
- Unknown diagnostics remain verbatim through the existing translation fallback;
  no new human-reviewed translation claim is made.
- Validation uses synthetic/offline responses and a restored local cache, not live
  JPL acceptance, complete astronomical header verification or legal clearance.

## Verification

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_jpl_ingestion.py backend/tests/test_release_checks.py -q
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
~~~

Tests exercise urllib's actual status/redirect processing with in-memory handlers,
not internet requests. They cover shared leases, restart/interruption, cache bounds,
original bytes, signature/epoch/target validation, contact privacy, recovery/backoff,
batch rollback, and backup/restore. See [actual results](../public-pilot-validation.md).
