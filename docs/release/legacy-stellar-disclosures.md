# Legacy stellar placement disclosures

November 25, 2026. This closes the release disclosure task, not the missing
historical-source evidence. No coordinates were recomputed or certified accurate.

Six fixed entries predate the provenance-backed star-catalog architecture. Their
original rows, retrieval timestamps, individual coordinate epochs and literature
references were not retained. New downloads cannot recover that history, so none
were fabricated. J2000 in the old frame describes claimed axes, not proof of a
measurement epoch. Stored epoch/last-sync values remain compatibility snapshot
timestamps, now explicitly identified as such.

| Record | What is actually represented |
| --- | --- |
| Alpha Centauri System | Nonphysical system marker, not a verified barycenter; radius is illustrative |
| Alpha Centauri A | Unverified fixed vector; original comments claim SIMBAD component astrometry with shared system parallax |
| Alpha Centauri B | Same limitation; no binary-orbit or independent-distance solution |
| Proxima Centauri | Unverified fixed vector; original SIMBAD/Gaia DR3 claim has no retained Gaia row/source identifier |
| Proxima Centauri b | Fixed negative-ecliptic-Z offset using a historical 0.04848 AU value, not an observed location or known orbital phase |
| Proxima Centauri d | Fixed positive-ecliptic-Z offset using a historical 0.02881 AU value, not an observed location or known orbital phase |

These numbers, IDs and folders remain for compatibility. Classification as a
planet is not a fresh confirmation-status check. No annual parallax, proper motion,
radial-velocity or orbital-phase propagation is performed. Positions are still
kilometers in the legacy Sun-centered ecliptic display convention; the approximation
is not a precise heliocentric astrometric reduction. Do not use them for navigation.

## What the application now exposes

Both new provider output and old SQLite records receive the visible existing
badge `Legacy placement: epoch unknown`, a lower-precision tier and plain-language
source/quality warnings. The additive `catalog_placement` API field identifies
target kind, source claims, unknown measurement/retrieval epochs, missing original
records and absent propagation. Cached reads apply these disclosures without
altering the saved vector, timestamp or database. Other provider IDs are untouched.
Renderer, camera and selection behavior are unchanged.

Source credits are retained, not reclassified as Apache-2.0 data. The metadata
describes historical claims, not an authenticated catalog extraction or legal
clearance. Existing [SIMBAD credits](https://simbad.cds.unistra.fr/guide/credits.htx),
[Gaia credits](https://www.cosmos.esa.int/web/gaia-users/credits) and
[Exoplanet Archive acknowledgements](https://exoplanetarchive.ipac.caltech.edu/docs/acknowledge.html)
remain applicable to their original sources. The Archive requests literature-level
credit when known; no missing reference is invented. SIMBAD's credit page was
unavailable to this review. The earlier ESA HTTP 451 was not circumvented.

Future precise stellar replacement is separate development, not a release
prerequisite. Replace these illustrations only with a reproducible, licensed,
epoch-aware provider. Tests protect all six positions, old-cache reads, explicit
unknown epochs and the nonphysical marker/offset distinctions.
