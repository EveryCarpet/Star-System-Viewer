# Ephemeris-sampled trajectories

## What the lines mean

The curved lines shown for major bodies are **ephemeris-sampled trajectories**. "Orbit trail" is the shorter UI and API name. Each line joins a finite set of physical positions calculated at different times. It is not:

- a circular animation;
- an osculating Kepler ellipse fitted by the viewer;
- a record of where the object has already traveled;
- or a spacecraft transfer path.

The line is centered on the UTC time selected in the simulation clock. The body marker is evaluated independently at the current clock time.

## Data split

The /api/orbits endpoint has two deliberate source paths.

### Major bodies

Mercury, Venus, Earth, Moon, Mars, Jupiter, Saturn, Uranus, and Neptune are sampled through the same centrally selected EphemerisProvider used by /api/simulation/state.

The current selection policy is:

1. The deterministic NASA/JPL approximate model is the default, even if a local kernel exists.
2. DE440s requires explicit development opt-in with supported physical-center targets.
3. An unavailable or unsupported DE440s request falls back as a whole to the approximate model.

See [controlled provider selection](provider-selection.md). Shadow mode leaves
the displayed approximate states and trajectories unchanged.

This keeps the displayed major-body position and its trajectory in the same provider, model, frame, units, and computational timescale. A trail is omitted with a warning if any of those properties changes inside its sampling window.

### Supplemental objects

Natural satellites other than Earth's Moon, selected asteroids, and outbound spacecraft continue to use remote JPL Horizons vector tables. A Horizons outage is reported in the response warnings array but does not remove successfully generated major-body trajectories.

The browser requests the major-body group first, so local trajectories can be displayed without waiting for every supplemental Horizons request.

## Time handling

GET /api/orbits accepts an explicit at_utc query parameter. Example:

    /api/orbits?objects=earth,moon,mars&at_utc=2025-01-01T00%3A00%3A00Z

An explicit Z or numeric UTC offset is required. Each provider performs its own documented computational-time conversion:

- DE440s converts UTC to two-part TDB with the existing bundled Skyfield tables.
- The approximate fallback evaluates its existing formulas with JD(UTC) and says so.
- Supplemental Horizons requests use UT date windows.

Applying a UTC time or selecting "Return to now" refreshes the trajectories. The ordinary one-second clock state refresh does not re-download or resample complete trajectories.

## Coordinates and units

Every OrbitTrail declares:

- origin_body;
- optional origin_object_id;
- reference_frame;
- position_unit;
- computational_timescale;
- provider_id;
- model_id;
- precision;
- requested UTC and sampled window boundaries;
- target definition;
- source record;
- known limitations;
- and fallback reason when applicable.

Positions are kilometers. Scientific coordinates remain separate from the viewer's AU display transform and camera rotation.

DE440s supported physical-center trails use heliocentric J2000 ecliptic coordinates.
The compact kernel only supplies system barycenters for Mars through Neptune;
the application does not substitute these for requested physical centers.
A request including unsupported physical centers falls back to the approximate
provider, with its existing limitations. Raw kernel barycenters remain available
in backend validation, not as silently relabeled planet centers.

## Moon origin

The Moon is the intentional exception to the Sun-centered display lines. At every sample epoch the service calculates:

    Moon center relative to Earth = Moon heliocentric position - Earth heliocentric position

The API therefore marks the Moon trail with:

    origin_body: Earth geocenter
    origin_object_id: earth

The browser translates those relative vectors to Earth's currently displayed position. This produces a useful lunar orbit around Earth while retaining explicit scientific origin metadata. It does not change the Moon or Earth state vectors.

The Moon window is 27.322 days, NASA's published approximate sidereal revolution period. Planetary windows are rounded one-revolution display windows based on NASA's published orbital-period tables. Window lengths control only where samples are requested; the ephemeris provider calculates every point.

Sources:

- [NASA Basics of Space Flight, Solar System orbital-period tables](https://science.nasa.gov/learn/basics-of-space-flight/chapter1-2/)
- [NASA Moon phases and 27.322-day revolution](https://science.nasa.gov/moon/moon-phases/)
- [JPL Horizons API](https://ssd.jpl.nasa.gov/api/horizons.api)

## Sampling and rendering

Each major trail contains 129 points, including a center point at the selected simulation UTC when the provider's valid range does not clip the window. Near a provider validity boundary, the sampling window is clipped rather than silently switching sources.

Each timestamp is calculated independently as
`start + (stop - start) * index / (sample_count - 1)`, using Python timedelta
arithmetic. This rounds each offset once to datetime's microsecond resolution,
rather than accumulating a rounded interval. The first and last points are
exactly the declared start and stop; no sample can exceed that window.
Very short synthetic windows can contain repeated timestamps at this resolution.
The approximate provider retains its existing whole-second evaluation behavior.

Kernel coverage remains authoritative in two-part TDB. Its UTC metadata is
rounded inward when the nearest representable civil timestamp lies just outside
coverage. The existing DE440s file needs one microsecond at each edge. Conversion
is checked against the unchanged TDB bounds, limited to two microsecond steps,
and cached for the life of the loaded kernel. An unrepresentable civil bound
fails explicitly as a time-conversion failure; no extrapolation is enabled.

See [boundary regression validation](trajectory-boundary-validation.md) for the
previous failure, exact edge timestamps and verification.

The Canvas viewer keeps all sampled points during right-drag camera rotation. Ordinary left-drag panning may temporarily decimate long lines for responsiveness. Full geometry returns when interaction stops.

The line renderer interpolates straight screen segments between adjacent physical samples. With 128 segments per revolution, these short chords read as curves at current Solar System scales. They should not be interpreted as continuous high-order interpolation between samples.

## Failure behavior

- Missing DE440s uses the documented approximate fallback.
- A missing body, such as the Moon in the approximate model, yields a warning and omits only that trail.
- A provider/model/frame/origin/unit/timescale change within one trail yields a warning and omits that incoherent trail.
- Non-finite coordinates are rejected.
- A supplemental Horizons failure leaves major trajectories visible.
- Unknown requested IDs are returned as warnings.
- Stale browser requests are ignored when a newer UTC trajectory request has started.

## Known limitations

- Compact DE440s has no physical-center states for Mars through Neptune; those requests use explicit approximate fallback, not barycenter substitution.
- The approximate fallback has no independent Moon state, so it cannot generate an Earth-relative lunar trajectory.
- Supplemental Horizons date-span requests use whole-day formatting.
- The renderer does not perform spline interpolation or uncertainty visualization.
- Trajectories are refreshed on explicit time changes, not continuously while high-speed time is running.

