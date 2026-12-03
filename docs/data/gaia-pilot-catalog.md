# Offline Gaia DR3 pilot importer

## Scope

This owner-only utility reads a small local CSV, screens its astrometry, calls
the existing stellar coordinate converter, and writes a new versioned JSON file.
It does not download observations, start a service, update the database, add
objects to the viewer, or change ephemerides. No Gaia observations were
downloaded for this implementation. The included fixture is synthetic test data.

## Quality policy

`ssv-gaia-dr3-pilot-v1` applies these explicit SSV pilot choices:

| Field or calculation | Accepted value |
| --- | --- |
| `source_id` | Positive decimal signed-64-bit identifier, retained as a string |
| Reference epoch | 2016.0 Julian years, TCB |
| Right ascension / declination | Finite degrees in [0, 360) / [-90, 90] |
| Parallax and formal parallax error | Finite and strictly positive, milliarcseconds |
| Parallax / formal error | At least 20 |
| Astrometric solution | 31 or 95 (five- or six-parameter solution) |
| RUWE | Greater than zero and no greater than 1.4 |
| Visibility periods | At least 9 |
| Duplicated-source flag | Explicitly false |
| Inverse-parallax point-estimate distance | At most 100 ly, plus the converter's 1e-9 ly numerical slack |

The [ESA Gaia DR3 field definitions](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html)
define the inputs. These thresholds are not an ESA certification of accuracy.
RUWE is a fit-quality diagnostic; visibility periods describe observational
coverage. Rejecting flagged or poor-fit sources can remove real nearby binaries
and crowded objects. The duplicated-source flag is not a stellar-system identifier.

A signal-to-noise threshold of 20 bounds the reported fractional parallax error
to 5%; it does not guarantee a true distance accurate to 5%. No parallax
zero-point correction, covariance propagation or statistical distance inference
is performed. This is not a complete 100-light-year census.

## Coordinates and uncertainty

Positions use barycentric ICRS Cartesian axes, light-years, and the J2016.0
catalog epoch. TCB identifies the catalog epoch convention, not a new clock
conversion or a live ephemeris. Proper motion and radial velocity are not
propagated. See [the coordinate convention](../astronomy/stellar-coordinate-system.md).

Each accepted row preserves the selected input astrometry and quality fields.
Each source remains an individual catalog source, with system membership
explicitly unresolved. Long catalog IDs never pass through floating-point numbers.

The output inverts parallax plus/minus one reported formal error to record an
asymmetric distance interval. It is a formal-parallax-only diagnostic, not a
posterior confidence interval; systematic errors are excluded. Sources whose
interval crosses 100 ly are flagged rather than silently described as certainly
inside the boundary. Selection itself uses the nominal inverse-parallax distance.

## Input, provenance and failure behavior

- UTF-8 CSV, optionally with a BOM; required column names match the query below.
- At most 256 rows, 1 MiB of CSV and 16 KiB of original ADQL.
- Missing headers, invalid CSV shape/encoding, duplicate valid IDs or exceeded
  bounds fail the entire import. Rows are never silently truncated or merged.
- Invalid scientific values and failed quality cuts are reported per row.
  Counts record the first failing rule, not every possible failure.
- Genuine-data mode requires the actual retrieval timestamp with an explicit
  UTC offset and the original query identifying `gaiadr3.gaia_source`.
- Provenance is caller-declared, not authenticated. Merely passing validation
  does not prove that a CSV came from ESA.
- Raw CSV SHA-256, byte count, column names, original query, query hash,
  normalized UTC retrieval time and policy version are retained.
- Query hashing preserves decoded text line endings and omits a UTF-8 BOM.
- Identical bytes, metadata and implementation produce deterministic output in
  the same Python environment. No current timestamp or machine path is embedded.
- Outputs are exclusive-create: an existing file is never overwritten.
- A valid input with no accepted rows produces an explicitly empty audit
  artifact and a nonzero exit code. Malformed input produces no artifact.
- Synthetic fixtures must mark every row `ssv_test_fixture=true`; genuine-data
  mode refuses that marker. Synthetic output makes no ESA-observation claim.

Keep the original CSV and query alongside the generated artifact to reproduce
an import. Unknown CSV columns are not copied into individual source records.

## Try the offline fixture

Run in PowerShell from the project root:

~~~powershell
$env:PYTHONPATH = "$PWD\backend"
.\backend\.venv\Scripts\python.exe -m app.import_gaia_pilot import `
  --input backend/tests/fixtures/gaia_dr3_synthetic.csv `
  --output pilot-data/gaia/synthetic-pilot.json `
  --input-kind synthetic-fixture
~~~

Expected: 8 input rows, 2 accepted and 6 rejected. The output is labeled
`synthetic-fixture`, not a map of actual stars. Choose a new output filename
when repeating the command; existing artifacts are deliberately protected.

## Import a genuine export later

No network operation is needed to print the reproducible, bounded query:

~~~powershell
New-Item -ItemType Directory -Force pilot-data/gaia | Out-Null
$env:PYTHONPATH = "$PWD\backend"
.\backend\.venv\Scripts\python.exe -m app.import_gaia_pilot query |
  Set-Content -Encoding utf8 pilot-data/gaia/pilot.adql
~~~

After downloading data is authorized, submit that ADQL manually in the
[official ESA Gaia Archive](https://gea.esac.esa.int/archive/) and export CSV.
Preserve the exact submitted query and record when the export was retrieved.
The query chooses at most 256 sources ordered by decreasing parallax, then ID.
This biases the pilot toward the nearest point estimates; it is not random or
complete. Quality screening occurs locally so exclusions remain auditable.

~~~powershell
.\backend\.venv\Scripts\python.exe -m app.import_gaia_pilot import `
  --input pilot-data/gaia/gaia-dr3-export.csv `
  --output pilot-data/gaia/gaia-dr3-pilot.json `
  --input-kind gaia-dr3 `
  --retrieved-at "ACTUAL_RETRIEVAL_UTC" `
  --query-file pilot-data/gaia/pilot.adql
~~~

Replace `ACTUAL_RETRIEVAL_UTC` with the actual source retrieval timestamp,
including `Z` or a numeric offset. Do not substitute a fabricated date or confuse
retrieval time with the catalog's J2016.0 astrometric epoch.

## Source credit and local files

Genuine records carry ESA/Gaia/DPAC attribution and a link to
[Gaia DR3 papers and citation guidance](https://www.cosmos.esa.int/web/gaia/dr3-papers).
Consult the [release guidance](https://www.cosmos.esa.int/web/gaia/data-release-3)
for the applicable acknowledgements and scientific citations before publication.
No Gaia dataset is redistributed in this slice, and no blanket public-domain
or Creative Commons license is asserted. Check the actual dataset's terms
before distributing an imported artifact; do not assume imagery terms apply.

Version-controlled files are code, tests, this documentation and the tiny
explicitly synthetic fixture. Raw exports, query copies and generated catalogs
belong under ignored `pilot-data/gaia/`, not public assets. This importer adds no
dependencies and has no runtime connection to either viewer.

## Validation

From the project root:

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_gaia_pilot_catalog.py -q --basetemp pilot-data/gaia/pytest-focused
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q --basetemp pilot-data/gaia/pytest-all
pnpm --dir frontend test
pnpm --dir frontend build
~~~

Use a dedicated test-only base-temp directory: pytest clears its base-temp
contents. Never point it at a folder containing exports or other user data.
The existing shared JavaScript tests also remain part of regression validation.
Tests exercise quality boundaries, units/axes, long IDs, metadata, malformed
inputs, bounded reads, deterministic output, offline CLI operation and refusal
to overwrite files. Numerical tolerances verify calculations, not Gaia accuracy.

## Next step

With download approval, validate one small genuine ESA DR3 export through this
pipeline and inspect its rejection report before considering any viewer integration.

