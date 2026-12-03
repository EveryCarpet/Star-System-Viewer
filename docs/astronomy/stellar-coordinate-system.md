# Stellar coordinate system

## Scope

`backend/app/services/stellar_coordinates.py` is a pure, dependency-free
coordinate converter for a future stellar catalog. It performs no network or
database access and is not connected to the viewer, simulation clock or planetary
providers. No Gaia rows, star markers, neighborhood rendering or routes are added.

## Direction and distance

Right ascension (RA) and declination describe a direction on the sky.
RA runs around the celestial equator; this API takes degrees, not hours, in
`[0, 360)`. Declination runs from `-90` to `+90` degrees, inclusive.
Parallax describes a star's small apparent shift as the observer moves.
The input is in milliarcseconds (mas), with 1,000 mas per arcsecond.

For a sufficiently well-measured positive parallax, the simple conversion is:

~~~text
distance_parsec = 1000 / parallax_mas
distance_ly = distance_parsec * 3.261563777167433
x_ly = distance_ly * cos(dec) * cos(ra)
y_ly = distance_ly * cos(dec) * sin(ra)
z_ly = distance_ly * sin(dec)
~~~

The trigonometric functions use radians internally. The result is an immutable
`StellarCartesianPosition` with explicit light-year units:

| Axis | Positive direction |
| --- | --- |
| X | RA 0 degrees, declination 0 degrees |
| Y | RA 90 degrees, declination 0 degrees |
| Z | North celestial pole |

This is a right-handed ICRS coordinate system, not ecliptic or renderer space.
ESA documents Gaia RA/declination in ICRS and parallax in mas in the
[DR3 main-table definitions](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html).

The named parsec conversion follows the IAU definition
`1 pc = (648000 / pi) au`, `1 au = 149597870700 m`, and a light-year as
light traveling at `299792458 m/s` for a Julian year of
`365.25 * 86400` seconds. See the
[IAU 2015 resolutions, B2 footnote 4](https://www.iau.org/static/resolutions/IAU2015_English.pdf).
The tests independently reconstruct the conversion from these definitions.
The number of digits is arithmetic precision, not a claim about a star's accuracy.

## Origin, frame and epoch

Every result carries:

~~~text
reference_frame = ICRS
reference_epoch = J2016.0
origin = solar_system_barycenter
~~~

The Solar System barycenter is its center of mass, not literally the center of
the Sun. Gaia's reference axes are aligned with ICRS; see
[ESA's reference-system description](https://gea.esac.esa.int/archive/documentation/GDR3/Data_processing/chap_cu3ast/sec_cu3ast_intro/ssec_cu3ast_intro_refsystems.html).

Gaia DR3's reference epoch is J2016.0, with its time coordinate expressed in
barycentric coordinate time (TCB), not a browser-local date or a UTC timestamp.
This module stores the epoch label only and does not convert time scales.
See [ESA's DR3 release summary](https://www.cosmos.esa.int/web/gaia/dr3).

Proper motion has **not** been propagated away from J2016.0, and radial velocity
is not used. Output is a catalog-epoch estimate, not a current or observer-apparent
position. Only DR3 inputs at that reference epoch belong in this converter; the
future importer must verify that assumption, not relabel another release.

Renderer-axis remapping must happen later in a separate display transform.
Combining this with SSV's heliocentric ecliptic planetary states will also require
an explicit scientific frame/origin/time conversion. A screen-axis swap alone
cannot make those scientific frames equivalent.

## A 100-light-year boundary

`parallax_mas_for_distance_ly(100)` returns approximately
`32.61563777167433 mas`. Smaller positive parallax means a larger inferred
distance. `position.is_within(100)` tests a barycenter-centered sphere and includes
the boundary; it does not use a manually curated star list.

The comparison allows `1e-9 ly` of floating-point slack. That is only numerical
tolerance, not a Gaia uncertainty estimate or a claimed exact physical border.
Tests include off-axis boundary cases and sources just beyond that slack.

## Validation and limitations

RA, declination and parallax must be finite; parallax must be positive. Invalid
angles, zero/negative/non-finite parallaxes, and invalid search radii/distances
raise `ValueError`. Values so extreme that the conversion cannot produce a
finite result also fail clearly rather than returning fictional coordinates.

The supplied API and astronomical formulas are unchanged. The implementation uses
stdlib `hypot` for the same Euclidean norm, avoiding squared-value overflow and
underflow, and guards overflow/underflow in the distance/parallax calculations.
These are numerical safeguards, not new astronomical models or dependencies.

Negative Gaia parallaxes can arise from measurement noise; they are not negative
physical distances. Do not take an absolute value, replace missing values, or
assign a location just to render a point. A later importer must apply explicit
parallax uncertainty/quality rules before choosing inverse-parallax distance.
No uncertainty cut, parallax zero-point correction, covariance propagation or
statistical distance inference is implemented here. Finite positive parallax
alone does not certify scientific suitability.

An individual Gaia source is **not yet a consolidated stellar system**. Later
ingestion must retain source identifiers and provenance and handle multiplicity
explicitly, rather than claiming each row is one independent system.

## Verify locally

From the project root, in PowerShell, using the existing environment:

~~~powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests/test_stellar_coordinates.py -q
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe -c "from app.services.stellar_coordinates import gaia_dr3_to_icrs_cartesian; print(gaia_dr3_to_icrs_cartesian(ra_deg=0, dec_deg=0, parallax_mas=1000))"
cd ..
~~~

Expected: `x_ly=3.261563777167433`, `y_ly=0.0`, `z_ly=0.0`,
with the frame, origin and epoch above.

Tests use synthetic directions and known unit definitions, not downloaded stars.
Typical numeric comparisons use `pytest.approx` at `1e-14` relative/absolute
tolerance; the 100-ly radius assertion allows `1e-12 ly`. These tolerances test
floating-point calculations, not observational accuracy.

## Offline pilot ingestion

The [Gaia pilot importer](../data/gaia-pilot-catalog.md) now applies explicit
quality rules before calling this converter. It produces a bounded, reproducible
local JSON artifact with provenance and rejection reasons. It does not add stars
to the viewer, propagate motion, or consolidate sources into stellar systems.
The converter itself remains a mathematical utility, not a quality filter.
