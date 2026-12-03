# Provider-selection validation record

Checked locally on 2026-09-22. No installation, external ephemeris requests,
kernel downloads, commits or deployment occurred. Existing unrelated working-tree
changes were retained. Only files beneath this project were edited.

## Automated results

| Check | Result |
| --- | --- |
| Before-change Python suite | 334 passed |
| Final full Python suite | 378 passed, 10.32 s |
| Focused selection + validated-DE440s suite | 115 passed, 4.77 s; included in full total |
| New controlled-selection cases | 44 passed; included in full total |
| Existing captured Horizons comparisons | All 44 passed; included in full total |
| Standard-library unittest discovery | 60 passed, 0.686 s; overlaps pytest total |
| Shared JavaScript unit suites | 71 passed |
| React unit suites | 9 passed |
| Authored/generated translation consistency | Passed |
| TypeScript + Vite production build | Passed |
| Scoped Git whitespace check | Passed; existing LF/CRLF notices only |
| Separate formatter/linter | Not configured in this repository |

The frontend JS bundle remains **700.44 kB minified / 192.14 kB gzip**.
The existing **500 kB** warning still appears and its threshold was not changed.
No frontend source, renderer, language assets, dependency manifest or lockfile
was changed by this slice.

The new tests cover default preservation, explicit configuration, invalid and
public-mode configuration, three fresh application processes, all six fallback
reason categories, cooldown/recovery, immediate recovery after changing epoch,
five barycenter-only planet cases, missing physical-state handling, identical
default/shadow objects and trajectories, velocity-null behavior, optional
velocity-delta arithmetic, target/frame/epoch matching, bounded concurrent
comparison retention, and private noncacheable diagnostics.

## Browser and HTTP results

Used a fresh project-local headless Edge profile, not the owner's browser
profile. Four loopback-only servers used a copied public object cache (60 object
records), with external server lookups disabled:

| Port | Mode | Target configuration |
| --- | --- | --- |
| 8012 | approximate | No kernel evaluation |
| 8013 | shadow | Sun, Mercury, Venus, Earth, Moon |
| 8014 | de440s | Sun, Mercury, Venus, Earth, Moon physical centers |
| 8015 | de440s | Sun, Earth, Jupiter: atomic approximate fallback |

`scripts/provider-selection-browser.test.mjs` recorded **33 successful scenario
records**, four modes, **zero unhandled JavaScript exceptions**. It checked:

- Exact equality of default and shadow API objects at the same current UTC,
  1900, 2025, and times near the lower coverage boundary.
- Byte-identical `/viewer` HTML across configurations.
- Historical pause, resume, 86400x acceleration, and return-to-now.
- Earth, Moon, Mercury, Venus, Jupiter and Neptune selection through existing
  object deep links, plus a nonzero renderer canvas.
- Existing provider badges: approximate in default/shadow, DE440s for the explicit
  physical subset, and approximate with fallback for mixed unsupported targets.
- Mare Tranquillitatis navigation in every mode. The shadow-mode Moon screenshot
  was visually inspected: textured disc, official labels and centered selected
  feature remained visible.
- HTTP 200 for `/health` and `/viewer` on all four servers.

Event handlers were invoked through browser DOM automation. This is not a
hardware-pointer test or a frame-rate benchmark. Upper-coverage dates cannot be
entered through the unchanged 1800-2050 UI; they were exercised through the API.
The added tests do not claim fresh lunar ephemerides in approximate mode: the
Moon's cached/parent-relative behavior remains an existing limitation.

## Coverage evidence

Actual civil labels from the central converter in this installed environment:

- Start: `1849-12-25T23:59:17.816161Z`.
- End: `2150-01-21T23:58:50.815539Z`.

These civil conversions inherit bundled historical/future leap-data assumptions.
Authoritative inclusive bounds are still `[2396752.5, 2506352.5] JD(TDB)`.

| UTC request | HTTP / result |
| --- | --- |
| 1849-12-25T23:59:16.816Z | 200, approximate, `out_of_coverage` |
| 1849-12-25T23:59:18.816Z | 200, DE440s physical centers |
| 2150-01-21T23:58:49.815Z | 200, DE440s physical centers |
| 2150-01-21T23:58:51.815Z | 422, both providers out of range; no fabricated state |

The integration tests additionally use converted two-part epochs 0.864 seconds
inside/outside both boundaries and verify immediate recovery at a valid epoch.
Existing nanosecond-scale graph-boundary tests remain unchanged.

## Scientific inputs preserved

- Local DE440s SHA-256:
  `c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2`.
- Captured Horizons fixture SHA-256:
  `38131bb457920d3da15c48ea49136d3b73418b6516b65ce7511bc0c914f4747e`.
- Existing independent-reference tolerances remain 0.001 km / 2e-9 km/s for
  non-Moon targets and 0.05 km / 1e-7 km/s for the Moon. These are regression
  tolerances, not universal physical accuracy claims.
- Approximate calculation/adapter and the UTC-to-TDB conversion implementation
  were not changed. Earth/EMB is not compared against Earth geocenter.

Ignored artifacts remain under `pilot-data/provider-selection/`: test temporary
directories, copied cache, isolated browser profile, screenshots, browser JSON
and HTTP boundary results. They are not inputs required to run the application.

## Remaining limits and next gate

Selection is intentionally atomic. The default ten-body physical request cannot
be satisfied by compact DE440s; a supported subset must be explicitly configured
for a successful development run. Outer planets are never quietly relabeled
barycenters. Shadow comparisons presently cover Sun/Mercury/Venus only, with
Earth/Moon/outer skips disclosed and no invented approximate velocities.

Existing static UI help still calls DE440s preferred, although the actual badge
and response metadata identify the approximate default. The no-UI-change
constraint was respected. The next small task is a separately authorized
provenance-copy consistency pass before any public exposure or default-provider
promotion; it should not alter positions or expand visualization scope.

Follow-up, 2026-09-25: that separately authorized copy pass is now implemented.
See [provenance-copy validation](provenance-copy-validation.md). This earlier
record is retained as a description of the provider-selection session, not a
claim that the old help text is still present.
