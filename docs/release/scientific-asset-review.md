# Scientific asset and source-use review

November 25 update: the lunar encoding finding below is resolved in the source
runtime labels. All 9,085 corrected records match the preserved UTF-8 source;
406 name fields and text in 856 records changed, with zero coordinate, ID, order
or clean-name changes. The audit now identifies both the historical Latin-1 and
corrected UTF-8 conversions. Its historical utf8_affected_names count remains 406;
remaining_affected_names is zero for the corrected file. See ../assets/moon-assets.md.
Old Windows ZIPs retain the old asset until the final package rebuild; comparing
them against the updated scientific index correctly fails rather than hiding drift.
The November 20 source-policy checks and historical evidence below are preserved.

Reviewed November 20, 2026. Scope: the explicitly allowlisted GitHub source and
the four physical scientific assets in the current Windows candidate. The
reviewed identities and source-policy results are in scientific-assets.json.
This is a technical source-use/evidence review, not legal advice, publication
approval, or a new scientific-accuracy certification.

## Concrete results

Eight groups cover 11 source files: Moon imagery/names, fixed numerical references,
JPL Table 1, legacy stellar definitions, composition summaries, conventional units
and marked synthetic/demo inputs. Runtime source files and astronomy algorithms
are unchanged. The standalone Gaia importer contains no bundled Gaia catalog;
the CSV fixture is marked synthetic. No CelesTrak response or personal database is
part of the reviewed release. Importing a private cache remains a user action.

### Reuse questions resolved for the selected scope

- NASA SVS states its material is public domain unless otherwise noted. The
  selected Moon Kit map has no separate restriction identified on its item page.
  Preserve NASA SVS / Ernie Wright credit, describe the optimized derivative and
  do not imply endorsement. This is an aesthetic color map, not scientific terrain.
  [Item and credits](https://svs.gsfc.nasa.gov/4720/),
  [SVS reuse guidance](https://svs.gsfc.nasa.gov/help/),
  [NASA media conditions](https://www.nasa.gov/nasa-brand-center/images-and-media/).
- The Gazetteer FAQ identifies its data as public domain and provides attribution
  guidance. Preserve IAU WGPSN/USGS credit, original feature identifiers and the
  distinction between official names and user pins.
  [Gazetteer FAQ](https://planetarynames.wr.usgs.gov/Page/FAQ).
- The current SSD FAQ expressly permits reuse of its public-domain data with
  citation, no implied NASA/Caltech/JPL endorsement and disclosure of modifications.
  This supersedes the older blanket permission question for the selected Table 1
  numbers and numerical reference/fixture files. It does not waive API usage rules
  or make a fixed reference a current ephemeris.
  [SSD FAQ](https://ssd.jpl.nasa.gov/faq.html).
- The Moon reference is derived numerical JSON, not a redistributed kernel or
  SPICE Toolkit. Preserve the existing DE440/NAIF/Park et al. credit and recorded
  frame, units and TDB evaluation. Kernel distribution rules and Toolkit rules are
  not interchangeable. [NAIF rules](https://naif.jpl.nasa.gov/naif/rules.html).

These are source-use conclusions for these specific files, not an Apache-2.0
relicensing of imported data. SSV-authored source remains Apache-2.0.

## Finding: lunar character decoding

The existing local Moon archive contains 9,085 matching SHP/DBF records and a CPG
file declaring UTF-8. Every current GeoJSON feature can be reproduced semantically
from those bytes with the historical Latin-1 decoder. This verifies the local
source-to-runtime relationship, not an authenticated historical network download
or byte-identical JSON serialization.

Decoding the same fields according to the declared UTF-8 gives:

| Check | Result |
| --- | --- |
| Records compared | 9,085 |
| Features with affected text | 856 |
| Official display-name fields affected | 406 |
| Origin/description fields affected | 408 |
| Quadrangle-name fields affected | 101 |
| Feature-type fields affected | 41 |
| Invalid source UTF-8 fields | 0 |
| Coordinates changed by decoding | 0 |

Counts overlap; do not sum them as unique features. clean_name may be unaffected
while the proper accented name is damaged. The GeoJSON raw properties also retain
the historical decoding error. The prep script's Latin-1 DBF decoder reproduces
the problem; it must honor CPG before preparing a corrected release.

This review deliberately does not rewrite the label file or rebuild the Windows
executable. Correct the converter and revalidate names, IDs, coordinates, search,
package identities and Moon performance as the next bounded change. Do not invent
new official names, rename private pins, or silently overwrite original sources.

## Moon reproducibility limits

Both raw files match the hashes recorded in October. The texture and GeoJSON
runtime hashes also remain unchanged. The raw TIFF is 243,289,792 bytes and the
raw GIS archive 23,839,830 bytes. Neither belongs in Git or the download.

The original retrieval times are unknown and remain null. Neither a file's mtime
nor this review date is a substitute. No image decoder was installed for this
review, so the WebP encoder/pixel-reproduction step is not claimed verified.
This is a reproducibility limitation, distinct from the documented NASA reuse
basis. Record the actual conversion tooling and preparation time at a deliberate
future preparation; do not replace current assets just to manufacture a receipt.

## Six legacy stellar records: historical source gaps

November 25: runtime disclosure is now implemented for all six new/cached records.
See [the exact limitations and compatibility behavior](legacy-stellar-disclosures.md).
This supersedes the implementation task below, not the missing source history,
unknown epochs or inaccessible terms. No number was recomputed or certified.

The exact IDs in horizons_ephemeris.py are alpha_centauri_system,
alpha_centauri_a, alpha_centauri_b, proxima_centauri, proxima_centauri_b and
proxima_centauri_d. Their source URLs and existing /about credits are retained.

The source comments identify SIMBAD J2000 coordinates, a shared system parallax,
Gaia-related Proxima values and Exoplanet Archive orbital sizes, but the original
rows, queries, retrieval dates and per-value literature references are missing.
The system marker is not a physical stellar center; the two planet placements are
fixed illustrative offsets, not evaluated orbital phases. No new reconstruction,
proper-motion propagation or star-map expansion is performed here.

The Exoplanet Archive requests archive and original-literature credit; this alone
does not recover the missing source records.
[Archive acknowledgement guidance](https://exoplanetarchive.ipac.caltech.edu/docs/acknowledge.html).
CDS/SIMBAD terms/credit pages were inaccessible through the review tool. The ESA
credit page returned HTTP 451; it was not retried through an alternate route.
Existing CDS/ODbL and ESA/Gaia/DPAC credit links remain, but current policy and
per-value provenance are not claimed reverified. Do not label the whole SSV code
or mixed cache as ODbL, or retroactively invent a historical catalog download.

## Satellite scope

Only ingestion/propagation code and synthetic tests are exported, not a provider
cache. The optional desktop CSV/OMM layer retains its existing persistent request
guards. The policy-page check timed out; no repeated request or catalog download
was attempted. November 18 remains the last documented successful policy review.
This does not close the separate question of operating a hosted public catalog
mirror/API. That is not the current GitHub/Windows distribution scope.

## Repeatable offline checks

From the repository root using the existing installed backend environment:

```powershell
.\backend\.venv\Scripts\python.exe -m app.scientific_asset_review --output pilot-data/release-review/science-NEW
.\backend\.venv\Scripts\python.exe -m app.scientific_asset_review --with-local-sources --output pilot-data/release-review/science-local-NEW
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_scientific_asset_review.py -q
```

The first command works without excluded raw inputs. The second requires the
existing local raw files; it does not fetch missing inputs. Add --package only for
a newly prepared package matching the current scientific index. The
review reads only explicit project-relative files, rejects linked/escaping paths,
enforces archive/record size limits and never extracts the ZIP. It verifies exact
hashes, refuses unreviewed physical assets newly added to the export list, and
compares the package's four physical scientific assets with the reviewed sources.
It does not inspect or certify embedded compiled code through those asset checks.

The source exporter independently checks this index against its already-vetted
in-memory inputs before writing a snapshot. It rejects changed/missing scientific
files and unreviewed physical assets, and includes open finding IDs in its receipt.
It does not read raw sources, install a decoder or turn a successful hash check
into publication permission.

Output is a new ignored review.json. Exit 2 with
scientific_evidence_checked_open_findings means the evidence check completed but
the documented findings remain open. Corruption or altered inputs raise an error;
there is no automatic refresh of expected hashes. Tests use synthetic local files.
Evidence for this session lives under
pilot-data/release-review/scientific-assets-20261120/.

## Validation

The November 20 working Python 3.12 and isolated release Python 3.14 suites each
passed 1,053 tests (45.49 s / 45.40 s). The focused science/export suites passed 58
tests; 34 cases were added in this slice. Standalone JavaScript passed 87 tests and
React passed 11. Translation consistency, TypeScript and the Vite production build
passed using existing installed dependencies; no installation or formatter/linter
policy was added. The unchanged 500 kB warning remains visible (702.14 kB main
chunk, 192.67 kB gzip).

The actual offline source/raw/package review completed with its expected exit 2:
11 reviewed files, four matching packaged physical assets and the lunar comparison
above. This is not an interactive viewer test, a new Windows build or separate-PC
acceptance. Exact exported-source test results and archive identity belong in the
external validation.json receipt beside the new source ZIP, not inside the ZIP
whose hash they describe. Snapshot validation resumed November 21 after a tool
approval service usage limit; the blocked export had not executed. Old source and
Windows candidates remain preserved. Continuation evidence lives under
pilot-data/release-review/scientific-assets-20261121/.

## Release impact

The previous generic JPL permission question is closed for the selected numerical
files; NASA/USGS reuse evidence is documented. The lunar source text is corrected;
the final package must include it. All six legacy records now expose truthful
source/epoch/offset metadata; missing historical evidence remains explicit. Texture-reproduction
history is a separately disclosed limitation, not a new license invented by SSV.
Windows redistribution terms, separate-machine acceptance and owner approval of
publication remain independent gates. No commit, account, upload or deployment
is authorized or performed by this review.
