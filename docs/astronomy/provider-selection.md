# Controlled provider selection and shadow comparison

## Current behavior

The application default is **NASA/JPL Table 1 approximate, offline**, even when
the ignored local DE440s kernel is present. Installing a kernel does not activate
it. Neither renderer, controls, labels nor badge code changed in this slice.
The existing approximate algorithm, UTC input, Earth/EMB alias and null velocities
are unchanged. The older `LocalDe440EphemerisProvider` remains as legacy code and
test coverage, but is no longer constructed by application selection.

`provider_selection.py` is the only construction/selection factory.
`app.main` constructs one provider at process startup and injects it into the
state and trajectory routes. Environment edits require a server restart; they
cannot switch a running simulation mid-request. No request parameter switches
providers, installs a kernel or reaches an external service.

## Local configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `SSV_EPHEMERIS_MODE` | `approximate` | `approximate`, `de440s`, or `shadow` |
| `SSV_DEVELOPMENT` | unset | Must equal `1` for either nondefault mode |
| `SSV_PUBLIC_MODE` | `0` | Must be `0` for either nondefault mode |
| `SSV_EPHEMERIS_TARGETS` | Sun, eight planets, Moon IDs | Comma-separated physical-center requests, not NAIF IDs |
| `SOL_SYSTEM_VIEWER_DE440S_PATH` | `backend/data/ephemeris/de440s.bsp` | Existing local kernel; never downloaded automatically |

Invalid modes, empty/duplicate/unknown target IDs, or public/nondevelopment
DE440s activation fail at startup with a configuration error. This switch is
not authentication: run development servers on `127.0.0.1`, never a public bind.

From the repository root in PowerShell, using the **existing** environment:

```powershell
$env:SSV_PUBLIC_MODE = '0'
$env:SSV_DEVELOPMENT = '1'
$env:SSV_EPHEMERIS_MODE = 'shadow'
$env:PYTHONPATH = "$PWD\backend"
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002 --no-access-log
```

Open `http://127.0.0.1:8002/viewer`. The approximate positions and existing
approximate badge remain displayed. To inspect comparisons, open
`http://127.0.0.1:8002/api/dev/ephemeris/shadow` after clock requests have run.
The diagnostics endpoint is loopback-only, read-only, and returns 404 outside
shadow mode or in public mode. It never initiates a comparison itself.

To explicitly test physical-center DE440s output, stop that development server,
then restart it with:

```powershell
$env:SSV_EPHEMERIS_MODE = 'de440s'
$env:SSV_EPHEMERIS_TARGETS = 'sun,mercury,venus,earth,moon'
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002 --no-access-log
```

Only these configured physical centers are returned on a successful DE440s
request. Other catalog objects remain on their existing cached/display behavior;
they have not become DE440s physical planets. No UI activation is automatic.
The existing badge already reflects the actual provider returned by the API.

To restore default operation, stop and restart with:

```powershell
$env:SSV_EPHEMERIS_MODE = 'approximate'
Remove-Item Env:SSV_EPHEMERIS_TARGETS -ErrorAction SilentlyContinue
Remove-Item Env:SSV_DEVELOPMENT -ErrorAction SilentlyContinue
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002 --no-access-log
```

These commands do not sync data or install dependencies. Ordinary owner startup
can still bootstrap an **empty** object database through the existing sync code;
use the existing populated cache. That separate catalog ingestion was not changed.

## Physical targets and atomic fallback

The validated evaluator derives actual target kinds, chains and coverage from
the kernel. This selection layer requires `physical_center` for every requested
ID. DE440s supports Sun, Mercury, Venus, Earth and Moon centers, but only system
barycenters for Mars through Neptune. Barycenters remain available in the raw
validated evaluator/reference tests, not substituted into physical requests.

For example, `sun,earth,jupiter` **falls back as a whole**. So does selecting
`de440s` without narrowing the default ten-body request. This is intentional:
there is no partial, mixed-provider snapshot masquerading as one scientific
solution. The fallback is the unchanged complete approximate snapshot, including
its explicitly documented Earth-Moon-barycenter compatibility alias and no Moon
state. Trajectory sampling retains its existing source-consistency guards.

The additive `selection` response block records mode, selected provider, actual
provider, requested physical targets, attempted model, fallback code/reason,
remaining retry delay, and shadow status. The existing top-level provider/model,
frame, origin, timescale, units, target definitions and `fallback_used` continue
to describe **returned positions**, never an unsuccessful primary attempt.
When available, failed physical-target selection retains the candidate kernel
inventory in `selection.attempted_kernel`, not the returned-state `kernel` field.

| Fallback code | Trigger | Retry behavior |
| --- | --- | --- |
| `missing_kernel` | Local file missing | Next request after 30 seconds |
| `integrity_failure` | Unreadable SPK or wrong SHA-256 | Next request after 30 seconds |
| `unsupported_physical_target` | Missing physical center or barycenter-only target | Re-evaluate next request; change configured target set on restart |
| `out_of_coverage` | Outside actual TDB bounds | Immediately retry a different epoch |
| `time_conversion_failure` | UTC-to-TDB conversion fails | Next request after 30 seconds |
| `kernel_evaluation_failure` | Evaluation/runtime failure | Next request after 30 seconds |

Failures release the kernel handle before a later retry. There is no timer or
background network task. Error text is fixed/sanitized and does not expose paths
or arbitrary exception contents. No per-frame kernel-error traceback is logged.
Kernels are assumed immutable while successfully open; restart after replacing
an already loaded file. There is no filesystem watcher or repeated per-frame hash.

DE440s coverage remains `[2396752.5, 2506352.5] JD(TDB)`, inclusive, enforced
with two-part time. The approximate model only covers 1800-2050. If neither can
answer, the endpoint returns 422 with the DE440s failure code and approximate
range error; it does not extrapolate. Existing viewers keep their last valid
state. The shared UI remains limited to 1800-2050, so the upper kernel boundary
must be tested through the backend rather than widening the controls.

## Bounded shadow behavior

- Always returns the approximate scientific snapshot. Comparison errors cannot
  mark displayed positions as a DE440s fallback or replace them with DE440s.
- At most one comparison every two monotonic-clock seconds, including requests
  made by trajectory sampling; requests during the interval are marked throttled.
- Keeps at most 16 immutable reports in process memory. Restart/close clears them.
  No automatic disk logs, telemetry, remote calls or indefinite history.
- Each report records the exact request UTC, both provider/model identities,
  candidate kernel/time metadata, fallback code/reason, and per-target states
  with their provenance. A failed candidate has no fabricated candidate states.
- Deltas are **DE440s minus approximate**, in km and, if both supply velocities,
  km/s; both component differences and Euclidean norms are stored. The current
  approximate adapter supplies no velocities, so current velocity deltas are null.
- Currently compares Sun, Mercury and Venus. The fixed mean-J2000-ecliptic frame
  spellings of these two known providers are explicitly recognized; arbitrary
  future providers/frames do not become comparable by string guessing.
- Earth is skipped because approximate Earth means EMB, not geocenter. Moon is
  skipped because the approximate model has no Moon. Outer physical planets
  are skipped because this compact kernel supplies their system barycenters.
  Skips are recorded individually with reasons, not hidden as zero differences.

Both models receive the same UTC instant; approximate still evaluates JD(UTC),
while DE440s evaluates converted two-part JD(TDB). Differences include both model
and time-treatment effects. **These deltas are not observational errors, accuracy
guarantees, or new tolerances.** The captured independent Horizons references,
their existing tolerances, conversion algorithm and kernel were not changed.

## Verification

From the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
node --test scripts/simulation-clock.test.mjs scripts/universal-search.test.mjs scripts/lunar-navigation.test.mjs
pnpm --dir frontend test
pnpm --dir frontend build
```

Other shared-unit suites remain part of full regression validation. Do not run
an indiscriminate `*.test.mjs` glob: some files require live servers and a test
browser. The focused backend command is:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_provider_selection.py backend/tests/test_validated_de440.py -q
```

`scripts/provider-selection-browser.test.mjs` tests three already-running local
servers (approximate, shadow, physical-center DE440s) and an **isolated** Edge CDP
profile. An optional fourth server can test `de440s` with `sun,earth,jupiter`,
which must fall back atomically. Override `SSV_PROVIDER_TEST_ORIGINS` (three or
four comma-separated origins) and
`SSV_CDP_ORIGIN` if needed; defaults are ports 8012/8013/8014 and 9225. Never point
it at your ordinary browser profile. It writes ignored screenshots and a JSON
report under `pilot-data/provider-selection/browser/`.

This session used copied public object-cache data, denied external server lookups,
and did not touch private drafts/annotations or the live owner's browser profile.
The browser checks exercise DOM event handlers, not hardware pointer actions or
frame-rate performance. The separately authorized 2026-09-25 copy pass now explains
the approximate default and explicit development opt-in in both viewers and About,
including all five translated interfaces. The dynamic badge and per-object
metadata remain the authority for each actual calculation. No selection logic,
provider default or scientific calculations changed in that copy pass.

See `provider-selection-validation.md` for recorded results.
See `provenance-copy-validation.md` for the later copy checks and the independently
discovered trajectory-boundary release blocker.
