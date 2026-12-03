# Roadmap

For release scope and remaining gates, see [GitHub release preparation](release/github-readiness.md).

Each milestone should end in a visible feature, an explicit scientific data boundary, tests, and updated documentation.

## Current priority: local-first open-source alpha

The project prioritizes a local-first, standalone source distribution over
requiring a hosted website. SSV-authored code is Apache-2.0; see
[license scope and packaging](release/apache-licensing.md).

Next: audit the proposed release boundary, separate code licensing from asset/data
distribution, and prove useful first-run behavior without the owner's private
environment or populated cache. Adapt the existing launcher rather than rewrite
the viewer. A friendly installer, tutorial, UI overhaul and paid host are not
prerequisites for a clearly labeled developer alpha.

As of 2026-09-15, measured on-demand translation delivery is implemented in both
viewers; see [the benchmark and limitations](performance/startup-loading.md).
Actual native-speaker review/corrections remain pending. On 2026-09-19, the locale
Docker-packaging omission was fixed, the runtime asset graph passed validation,
and backup/restore was rehearsed against the real cache on an isolated local public
server. See [the evidence and remaining gates](public-pilot-validation.md).
The Linux-container, restart and recovery rehearsal subsequently passed on October
5-6. Source-use and human-review questions remain open; actual-host gates apply
only if a hosted deployment is pursued. The numbered longer-term astronomy roadmap
below is not authorization to resume the 100-light-year map, terrain or major
visualization work instead of making the existing project safe and usable.

Proposed first cohort, not yet recruited: five consenting adult first-time users,
20 minutes each, spanning casual astronomy interest, an educator and a space
enthusiast. After first-run reliability is established, test installation/opening
and the real viewer with no guided tutorial: find Earth, inspect an epoch/source
caveat, use available lunar data, save/reopen a pin, and recover from unavailable
data. A localhost object URL is not publicly accessible; sharing requires another
installation or an explicitly chosen reachable host. Record anonymous task success, time, misunderstandings and their
own description of its usefulness, without recording private notes or searches in
analytics. Ask what they would return for before asking about optional support or
paid value. This is qualitative problem discovery, not a revenue/capacity forecast.

## 1. Deterministic simulation clock

Complete for the Sun and eight major-planet display states. UTC controls, Julian Date conversion, JPL's 1800-2050 approximate model, data-quality badges, fallback behavior, and focused tests are implemented.

## 2. Ephemeris-provider boundary

Complete. The current NASA/JPL approximate model is accessed through a provider protocol and adapter, AU-to-km conversion is centralized, API provenance is explicit, the Earth-Moon-barycenter compatibility alias is disclosed, and the endpoint supports dependency-injected replacement providers.

## 3. Local high-precision planetary provider

Complete. Local DE440s is evaluated at TDB through Skyfield, converted to heliocentric J2000 ecliptic kilometers and kilometers per second, and exposed with separate Earth-geocenter and Moon-center states. Missing or unusable local data automatically falls back to the approximate provider with visible disclosure.

## 4. Clock-consistent orbital trajectories

Complete. Major-body trails are sampled through the selected provider over bounded one-revolution display windows, carry explicit source/frame/origin/unit/timescale metadata, and are centered on requested UTC. The Moon is sampled relative to Earth. Separately sourced Horizons trails remain supplemental and fail independently.

## 5. Usable Solar System navigation

In progress. The React renderer shares the clock, major-body state, and trajectory endpoints. Universal search now covers catalog bodies, adopted lunar features, and lazily loaded Earth satellites, with keyboard/pointer focus, lunar markers and source details. Satellites use a separate Earth-centered TEME snapshot inspection. Satellite orbit tracks, full lunar keyboard-navigation parity, and broader accessibility remain later slices.

## 6. Provenance-backed nearby-star dataset

Paused while the public-space-object foundation advances. The full public SATCAT is cached and searchable at `/catalog`; selected Earth objects use locally cached OMM and SGP4, with explicit unavailable positions. Private lunar SurfaceAnnotations and bookmarks now use IndexedDB with import/export in the backend viewer/catalog; see [saved places](private-saved-places.md). Named collections, legacy TLE-feed migration, authoritative lunar elevation queries, a generic uncertainty-aware SurfaceAsset registry and terrain LOD remain later slices.

Create a reproducible, source-documented subset of nearby stellar systems. Store source identifiers, coordinates, distance or parallax, source epoch, multiplicity decisions, and proper-motion limitations. Apply the eventual 100-light-year boundary as a data rule.

## 7. Interstellar neighborhood view

Render the nearby-system dataset in a dedicated light-year-scale view with selection, filters, labels, camera reset, and honest stellar-size exaggeration.

## 8. Explicit scale transition

Provide a clear UI transition between AU-scale Sol space and light-year-scale stellar space. Do not place planets and stars on one misleading linear scale.

## 9. Route and travel-time comparisons

Extend the current first-pass transit estimator with named propulsion assumptions, acceleration limits, relativistic warnings where applicable, and routes between stellar systems.

## 10. Reliability and delivery

Add broader browser tests, API integration tests with isolated databases, asset checks, performance budgets, keyboard/accessibility coverage, and a documented deployment path.
