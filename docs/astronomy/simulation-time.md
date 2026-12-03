# Simulation time and planetary ephemeris providers

## Scope

The time-aware layer returns model-supported states for an explicit UTC timestamp
(Sun/eight approximate solutions by default; configured physical-center targets
for development-only DE440s):

- `GET /api/simulation/state?at_utc=...` obtains a stateless provider snapshot.
- `GET /api/objects` returns the latest successful synchronized catalog snapshot.
- Both browser viewers overlay clock-driven provider states onto the wider cached catalog.
- If the time endpoint fails, the last computed state or cached snapshot remains usable.

The default provider is NASA/JPL Table 1, unchanged mathematically. Local validated DE440s requires explicit development configuration; shadow mode records comparisons without changing positions. Neither path queries an external service during clock animation. See [provider selection](provider-selection.md).

## Provider boundary

`backend/app/services/ephemeris_provider.py` defines provider-neutral `BodyState` and `EphemerisSnapshot` records. Each snapshot carries requested UTC, provider/model identifiers, precision, computational timescale, origin, reference frame, units, validity interval, source metadata, and limitations. Each body state carries an explicit target definition and optional velocity.

`backend/app/services/provider_selection.py` is the only selection point. It creates
a `ControlledEphemerisProvider` with an approximate baseline and, only when
explicitly configured for development, a validated DE440s candidate. The legacy
fallback class remains for direct evaluator regression tests, not app selection.

The FastAPI route receives this chain through dependency injection. `SimulationStateService` translates its result into the stable Pydantic API response; route and viewer code do not call either calculator directly.

## Development-only DE440s provider

The validated provider reads NASA/JPL's compact DE440s SPK using the existing jplephem evaluator and Skyfield time/frame utilities. Installation, official URLs, checksum, and the ignored kernel location are documented in `de440.md`.

For each request it:

1. Normalizes the explicitly offset timestamp to UTC.
2. Uses Skyfield's bundled tables to represent the same instant in TT and TDB.
3. Evaluates DE440s using the separate whole/fractional JD(TDB) parts.
4. Subtracts the Sun's simultaneous barycentric state to create geometric heliocentric states.
5. Rotates the vectors from ICRF into Skyfield's fixed J2000 ecliptic frame.
6. Returns kilometers and kilometers per second.

The API exposes JD(UTC), JD(TT), and JD(TDB) separately. It never labels a UTC Julian Date as JDTDB.

## Fallback approximate provider

If DE440s is missing, unreadable, incompatible, or outside its coverage, the chain asks the existing approximate provider to answer. The response then uses the approximate provider's own identifiers and badge, adds `fallback_reason`, and places a disclosure in `limitations`.

The approximation wraps NASA/JPL Solar System Dynamics Table 1 mean orbital elements for 1800-2050. It computes in astronomical units, then `app.astronomy_units.position_au_to_km` performs the single conversion to API kilometers using the exact IAU 2012 astronomical unit. It uses JD(UTC) directly, labels that honestly, and returns null velocities rather than finite-difference inventions.

## Time behavior

Browser controls display and accept UTC. The `datetime-local` field has no browser timezone, so the application deliberately interprets its fields as UTC. The API rejects timestamps without `Z` or a numeric offset.

The browser `SimulationClock` keeps simulation time separate from rendering time. Pause, resume, rate changes, exact-time selection, and return-to-now preserve an anchored simulation timestamp before changing clock state. Browser-clock tests inject wall times for deterministic behavior.

Skyfield's `load.timescale(builtin=True)` avoids runtime network calls. TT is TAI plus 32.184 seconds; TDB is the barycentric dynamical scale used to evaluate the JPL kernel. At 2025-01-01T00:00:00Z the application deterministically obtains:

```text
JD(UTC) 2460676.500000000
JD(TT)  2460676.500800741
JD(TDB) 2460676.500800740
```

Future UTC dates cannot include leap seconds not yet announced when the installed Skyfield release was published. Updating Skyfield updates its bundled time data.

## Offline conversion metadata (2026-09-22)

The earlier conversion slice added an additive `time_scales` block, independently
of the ephemeris provider. That slice did not change provider selection, activate
a kernel, or feed a new time into the approximate planetary equations.

The repository already contained a local DE440s implementation and an ignored
kernel before this work. That implementation is preserved, not newly enabled.
For this slice's HTTP verification, the existing kernel-path override selects
an absent test path so the running validation server uses the approximate fallback.
That was the verification configuration for the earlier conversion slice.
The current default and development gates are now documented in `provider-selection.md`.

### Meaning of the four clocks

- **UTC** is the user-facing civil clock, with leap seconds.
- **TAI** is continuous International Atomic Time.
- **TT** is Terrestrial Time (formerly Terrestrial Dynamical Time), offset from
  TAI by 32.184 seconds.
- **TDB** is Barycentric Dynamical Time, used for Solar System ephemeris evaluation.

UTC-to-TDB conversion depends on leap-second data as well as the library's
relativistic time conversion. The installed Skyfield 1.55 package runs with the
existing Python 3.12.14 environment and already provides the needed conversion
and local data. No package installation, homemade leap table or custom TDB
approximation was necessary. See [Skyfield's time documentation](https://rhodesmill.org/skyfield/time.html)
and its [two-part Julian Date API](https://rhodesmill.org/skyfield/api-time.html).

### Contract and selection

`app.services.astronomy_time` defines frozen `JulianDateParts` and
`EphemerisTimeScales` records and the `AstronomyTimeConverter` protocol.
`select_astronomy_time_converter()` is the sole converter-selection point.
Library initialization is lazy and uses only `load.timescale(builtin=True)`;
there is no automatic IERS, leap-second or kernel download.

Each record carries normalized aware UTC, four explicitly scaled two-part
Julian Dates, the converter ID, packaged-data source/version/hash, offline and
provisional flags, and warnings. Naive datetimes fail with a clear error.
Offset-aware input is normalized without losing its microseconds.

TAI/TT/TDB retain Skyfield's whole-day and fractional-day components.
Do not immediately add these into one float for precision-sensitive evaluation:
around contemporary dates a single float loses distinctions that the two parts
can retain. The `.value` property is only a convenience for compatibility and
coarse comparisons. The existing `time_scales.py` shim now delegates conversion
here and reconstructs the identical TT parts for its legacy Skyfield consumer.
No planetary position algorithm or SPK target mapping changed.

### UTC Julian Date convention

The new metadata uses a UTC **quasi-Julian Date**: midnight's calendar JD plus
the fraction of that actual UTC day. Skyfield's packaged transitions determine
the day length. A positive-leap-second day has 86401 seconds, not 86400.
Use TAI or TT for elapsed SI-time subtraction, not UTC quasi-JD.

Python datetime cannot express a literal `23:59:60`, so this input contract
does not accept leap-second literals. It does correctly account for the elapsed
atomic time between representable instants spanning one.

The old top-level `julian_date_utc` remains unchanged for compatibility with
the approximate model's nominal 86400-second civil-date calculation. It can
differ from the new quasi-JD on leap-second days. The metadata explicitly names
its convention. Neither number is TDB.

### Honest provisional status

Skyfield 1.55's bundled `skyfield/data/iers.npz` exposes transitions but no
published validity-expiry field. SSV records the package version and SHA-256
rather than inventing an expiry from package release time or Earth-rotation
predictions. It conservatively treats dates before the first recorded transition
or after the last recorded transition as provisional.

In this installed package those transition instants are 1972-07-01 and
2017-01-01. The latter is **not** an assertion that the leap table expired in
2017 or that later offsets are wrong. It is the limit of the recorded transitions
when no explicit validity horizon is supplied. Current and future dates therefore
carry a warning about the assumed unchanged offset. Historical dates preceding
the table are also flagged; earlier UTC adjustments are not modeled by this
adapter. The warning policy depends on packaged data, not today's wall clock.

### API and failure behavior

An available block contains `requested_utc`, `julian_dates.utc/tai/tt/tdb`,
`julian_date_unit: day`, `utc_julian_date_convention`, `converter_id`,
`leap_second_source`, `offline`, `provisional`, and `warnings`.
Every Julian-Date entry includes `part1`, `part2`, and its explicit `scale`.
The matching TypeScript union accepts available/unavailable blocks and retains
compatibility with older responses that have no block.

The approximate provider still reports `JD(UTC) used directly; no UTC-to-TDB
conversion`. Its badge, positions, null velocities and limitations are unchanged.
The new metadata makes TDB available for later provider work; it does not claim
the approximate solution was computed at TDB. The legacy top-level TT/TDB values
remain null for that provider.

Selection, conversion or serialization failures return only:

~~~json
{"status":"unavailable","warnings":["time-scale conversion unavailable"]}
~~~

The technical exception is logged locally, not exposed in that API block.
An unavailable conversion never replaces or removes approximate body positions.
The separate legacy SPK compatibility error is sanitized as well.

### Reference and verification

The [official JPL/NAIF Cassini lesson](https://naif.jpl.nasa.gov/naif/lessons_wgc_r5.html)
lists UTC `2004-06-11T19:32:00Z` and expected TDB JD `2453168.314631800`.
For installed Skyfield 1.55:

~~~text
part1(TDB) = 2453168.0
part2(TDB) = 0.3146317662381088
float sum  = 2453168.314631766
difference = -3.3993273973464966e-8 days (about -2.937019 ms)
tolerance  = 5e-8 days (4.32 ms), absolute, with no relative tolerance
~~~

This is a reference-case check, not a universal claim of millisecond accuracy
for all historical or future UTC values. Additional tests retain one-microsecond
steps in the two parts, verify the 2016 leap-second boundary, deny network access
during cold conversion, exercise offline public startup, inject converter failures
and compare approximate coordinates exactly before/after adding metadata.

From the project root in PowerShell:

~~~powershell
New-Item -ItemType Directory -Force pilot-data/time-conversion | Out-Null
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_astronomy_time.py -q --basetemp pilot-data/time-conversion/focused-tests
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q --basetemp pilot-data/time-conversion/full-tests
node scripts/universal-search.test.mjs
node scripts/lunar-navigation.test.mjs
pnpm --dir frontend test
pnpm --dir frontend build
curl.exe -f http://127.0.0.1:8001/health
curl.exe -f "http://127.0.0.1:8001/api/simulation/state?at_utc=2004-06-11T19%3A32%3A00Z"
curl.exe -f http://127.0.0.1:8001/viewer
~~~

Port 8001 is the isolated validation server used for this slice; use the port
of your own running server. Pytest clears its base-temp directory, so reserve
the listed test folders for generated test data only. The existing shared
JavaScript suites and standard-library backend suite also remain regression gates.

### Validated provider integration

The [opt-in DE440s evaluator](de440.md#validated-two-part-contract-backend-opt-in)
now passes the converted TDB parts directly into SPK evaluation and returns
kernel-derived target identities and coverage. It reuses the exact evaluated
time in simulation metadata and retains the approximate fallback. It is not
activated by default; explicit development configuration and bounded shadow
diagnostics are now available through the central factory.

## Coordinates and units

Development-only DE440s scientific output uses:

- Origin: Sun center.
- Frame: heliocentric ecliptic and equinox of J2000 (`ECLIPJ2000`).
- Position unit: kilometer.
- Velocity unit: kilometer per second.
- Evaluation epoch: the requested UTC instant, also represented as TT and TDB Julian Dates.
- State interpretation: simultaneous geometric vectors, not observer-apparent positions.

Renderer conversion remains separate. The backend-served viewer converts kilometers to astronomical units. The React renderer preserves linear distance ratios at 15,000,000 kilometers per scene unit, then remaps scientific ecliptic `(X, Y, Z)` to Three.js `(X, Z, Y)` so ecliptic north is visually up. Camera projection and axis handling do not alter the stored provider coordinates.

## Body identity

DE440s contains distinct center segments for Mercury, Venus, Earth, and Moon. When explicitly selected for supported physical targets, the endpoint identifies Earth as NAIF 399 and Moon as NAIF 301. The Earth-Moon-barycenter-as-Earth alias remains in the approximate default/fallback with its original disclosure.

The compact kernel contains system barycenters for Mars, Jupiter, Saturn, Uranus, and Neptune rather than center-of-body segments. The raw evaluator labels these explicitly; the application wrapper refuses them as physical-center requests and falls back atomically. The application does not invent corrections.

## Coverage and visual limitations

- DE440s covers TDB JD 2396752.5 through 2506352.5, approximately 1849-12-26 through 2150-01-21 UTC.
- The viewer keeps its current shared 1800-2050 UI range. Requests before DE440s coverage fall back to the approximate model.
- States omit observer light-time, aberration, atmospheric, and topocentric corrections.
- Major-body trajectories are sampled through the same selected provider as the clock state. Horizons remains supplemental for small bodies, natural satellites, and spacecraft.
- Small bodies, most natural satellites, spacecraft, artificial satellites, and stellar objects retain their separately stated epochs or propagation times.
- Planet radii and marker sizes are visually exaggerated; interplanetary position distances remain proportional.

## Verification

Tests verify UTC normalization, fixed TT/TDB values, provider protocol conformance, explicit units/frame/origin metadata, separate Earth and Moon center states, real DE440s velocity vectors, fixed reference positions, Earth-Moon distance, compact-kernel range rejection, missing-kernel fallback, fallback disclosure, API dependency injection, and data-driven viewer badges.
