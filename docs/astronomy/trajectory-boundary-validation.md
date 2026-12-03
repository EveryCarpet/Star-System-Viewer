# Trajectory endpoint and coverage validation

Validated: 2026-09-25.

## Outcome

The reported valid-date orbit failure is fixed without changing the default
provider, astronomical position formulas, renderer, camera, controls, labels,
assets or dependencies. No kernel was downloaded, commit made or deployment
performed. Work was confined to this project and unrelated edits were preserved.

The approximate provider remains default. DE440s remains development opt-in.
Positions at a requested epoch are unchanged; only the sampled trajectory times
and advertised civil coverage bounds are corrected.

## Two rounding defects

1. The sampler divided a date window into 128 intervals and rounded that interval
   to microseconds before multiplying it by each index. Rounding accumulated.
   For Neptune at 2026-09-01T12:00:00Z, the last sample exceeded the approximate
   model's end date by 64 microseconds. A valid request returned HTTP 422.
2. DE440s' exact two-part TDB coverage limits were converted to the nearest
   microsecond UTC. Both civil endpoints rounded slightly outside the kernel.
   Clipping a trajectory to those advertised UTC limits could omit the trail or
   trigger fallback despite the requested center epoch being valid.

Each offset is now computed from the full window, with only one datetime
rounding. Exact start/end timestamps are included. All intermediate times remain
in range and nondecreasing. There is no new epsilon in the kernel coverage test.

Civil DE440s bounds are checked against the original TDB coverage and, only if
needed, moved inward by one datetime tick at a time (at most two microseconds).
They are calculated once per kernel open, reset on close, and fail explicitly if
safe conversion is impossible. The current local kernel's resulting limits are:

| Boundary | Evaluable civil UTC |
| --- | --- |
| Lower | 1849-12-25T23:59:17.816162Z |
| Upper | 2150-01-21T23:58:50.815538Z |

These use the bundled time-table assumptions, including provisional historic
and future civil-time conversion. Kernel coverage remains exactly
[2396752.5, 2506352.5] JD(TDB), inclusive. The adjacent outward UTC microsecond is
rejected in each case. Existing Horizons-reference tolerances are unchanged.

## Files

- `backend/app/services/ephemeris_trajectory_service.py`: independent full-window
  timestamp offsets, avoiding accumulated interval rounding.
- `backend/app/services/validated_de440_ephemeris_provider.py`: checked, cached
  inward civil coverage bounds and time-conversion error classification.
- `backend/tests/test_trajectory_boundaries.py`: 37 offline regression cases.
- `scripts/lazy-languages.browser.mjs`: removes the one-second avoidance workaround
  and requires usable trails at the formerly failing timestamp.
- README and astronomy documentation: corrected sampling description, current
  opt-in/fallback policy, resolution of the previously recorded blocker.

## Verification

Baseline: 378 existing backend tests passed. Before the fix, the first 35 new
cases produced 27 failures and 8 passes, including the real orbit API failure
and both DE440s civil boundaries. Two further tests check bounded failure and
kernel-lifetime caching.

Final checks:

| Check | Result |
| --- | --- |
| Full Python suite | 415 passed in 15.33 seconds |
| Standard-library unittest runner | 60 passed (also covered by pytest) |
| Shared JavaScript suites | 76 passed |
| React unit tests | 9 passed |
| TypeScript / production build | Passed |
| Release asset validation | Passed: 34 assets, 536 messages per locale, 9,085 lunar records |
| Six-language active viewer/catalog/About browser suite | Passed |
| Active and React lazy-language browser suite | Passed at the formerly failing epoch |
| HTTP health/viewer on isolated ports 8000 and 8001 | 200 |
| Live orbit API at 2026-09-01T12:00:00Z | 200; Earth/Neptune each have 129 samples and exact endpoints |
| Scoped whitespace check | Passed; existing README LF/CRLF conversion notice only |

Tests cover 5/129/257 samples, microsecond windows, multiple clipped dates and
both coverage edges, exact endpoints, all eight approximate planet trails,
missing Moon warnings, requests outside coverage, explicit physical-center
DE440s trails, Moon-minus-Earth composition, shadow/default equivalence and
missing-kernel fallback. Existing independent Horizons regressions also pass.

Browser checks preserve paused time, unfinished UTC fields, private drafts,
official lunar search names, translated Earth search, pause/resume, canvas
identity and language-cache fallback/retry behavior. Tests used a copied public
60-object cache, read-only loopback APIs and an isolated Edge profile. They did
not touch the owner's private storage, sync remote data or measure hardware FPS.

Separate screenshot/DOM inspection confirmed eight loaded major-body trajectories
at that exact paused timestamp in both viewers, with no uncaught JavaScript
exceptions. Ignored artifacts are under `pilot-data/trajectory-boundaries/`.
Temporary API, Vite and isolated browser processes were closed after verification.

The production JavaScript bundle remains 700.83 kB / 192.27 kB gzip, with the
existing 500 kB warning unchanged. No dependencies or lockfiles changed.

## Reproduce

From the repository root with the existing environment:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_trajectory_boundaries.py -q
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
pnpm --dir frontend test
pnpm --dir frontend build
```

With the normal local backend running:

```powershell
curl.exe -f "http://127.0.0.1:8001/api/orbits?objects=earth,moon,neptune&at_utc=2026-09-01T12%3A00%3A00Z"
```

Expected: HTTP 200, Earth and Neptune trails with 129 points each, exact window
endpoints and an explicit unavailable-Moon warning in approximate mode. Set the
same UTC in either viewer: all eight available major-body paths should load,
while the Moon remains on its existing cached/display behavior.

Browser regression commands require the isolated setup described in
`docs/interface-languages.md`:

```powershell
$env:SSV_PILOT_ORIGIN = "http://127.0.0.1:8001"
node scripts/i18n.browser.mjs
node scripts/lazy-languages.browser.mjs
```

## Limits and next step

This is not an accuracy upgrade. The approximate Earth/EMB alias, unavailable
approximate Moon, limited physical-center support in DE440s, provisional time
tables and finite straight-segment trails retain their documented limitations.
Sample timestamps remain microsecond-resolution civil datetimes, not arbitrary
precision instants. No test tolerance was widened.

Next: perform the local Linux/container public-pilot packaging rehearsal,
including health/readiness, source assets and backup/restore, without publishing
or creating paid services. Human translation review and actual-host/cohort
validation remain separate release gates.
