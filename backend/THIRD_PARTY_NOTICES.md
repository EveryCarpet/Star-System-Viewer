# Third-party sources and notice-review status

Review updated 2026-11-20. This is a source-credit index and an explicit list of
gaps, **not** a complete binary notice bundle or a grant of upstream rights.
SSV's Apache-2.0 license applies only within the scope in LICENSING.md.
Keep original upstream notices with anything redistributed.

## Software

The backend uses Python, FastAPI, Uvicorn, Pydantic, SGP4 and Skyfield with
their transitive dependencies. The separate React build uses React, React DOM,
Three.js and its build toolchain. The Windows package uses pywebview, pythonnet,
native components and a PyInstaller-built runtime. They retain their own terms,
including any bundled subcomponents. Dependency metadata is not a substitute
for their actual license/NOTICE files.

SSV's offline app.release_notices collector preserves installed notice bytes
and hashes. The Windows builder emits build-environment-notices; its scope is
the build environment, not the exact frozen binary dependency closure.
The Linux image's Python and Debian inventory must be regenerated for each
changed image. Neither inventory covers the separately built React bundle.
See the source project's docs/release/software-notices.md.

The missing proxy_tools 0.1.0 notice is now preserved from the upstream repository
https://github.com/jtushman/proxy_tools at commit
db43f1e35d4f90a65c5a4d56d9e9af88212ec6e6. Its published 0.1.0 archive,
installed source and pinned upstream source are byte-identical. The original
BSD-form notice and verification record live in third_party/proxy_tools/0.1.0/
in the source project. Future Windows builds also carry them in
bundled-software-notices/notice-texts.zip. The upstream MIT metadata conflicts
with its BSD source header/notice; both are recorded, not silently rewritten.
This resolves the missing text, not every legal question about the dependency.
Five bundled Microsoft.Web.WebView2 SDK 1.0.3856.49 DLLs were also matched
byte-for-byte to Microsoft's versioned NuGet archive. Its original LICENSE.txt
and NOTICE.txt, including upstream third-party attributions, are retained under
third_party/microsoft-webview2/1.0.3856.49/ and copied to the artifact-bound
notice archive. Source: https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.3856.49/License
This is the SDK, not the external WebView2 browser Runtime. Remaining native
review includes VC/UCRT, Python-native components, NumPy/OpenBLAS and pywebview
WebBrowserInterop. No Microsoft runtime is installed by this change.

The Windows builder now also records actual embedded-module membership,
compiled dependency-source comparisons and collected-file hashes with a selected
notice archive. See the source project's docs/release/windows-notice-audit.md.
This artifact-bound evidence is stronger than a build-environment list but
does not make each carrying package's license cover its vendored native DLLs.

November 17: third_party/native-wheels/provenance.json records exact upstream
wheel/hash matches for all 33 package-carried native files in the controlled
Windows candidate, plus its 33 preserved dependency notice files. The build audit
rejects changed reviewed versions, file membership, binary bytes or notice text.
No wheels or DLLs are vendored with those small receipts. NumPy's original
LICENSE.txt includes OpenBLAS, LAPACK and GCC runtime/exception texts; they are
preserved in full, not replaced by SSV's Apache notice. The pywebview wheel
contains both WebBrowserInterop DLLs and its original BSD notice. Upstream's
tagged interop/mshtml source project identifies the interop build context.
These matches establish source/notice evidence, not blanket legal clearance,
reproducibility, a direct Microsoft archive match or approval to ship the
customized development Python runtime. See docs/release/windows-native-sources.md.

November 19: the newer official-Python Windows candidate has 56 verified native
dependency/runtime files (28 Python archive, 28 dependency wheel), not the older
build's counts above. Its component review covers 28 Python package records,
31 logical components and all 73 preserved notice/provenance files. The three
Microsoft runtime candidates match upstream Python/NumPy distributions; this is
not direct Microsoft redistributable authorization. Downstream distribution terms
and the final recipient guide remain open. See docs/release/windows-distribution-review.md
and third_party/windows-distribution/review.json for the exact artifact scope.
Retain the full original archive, including GCC/PyInstaller exceptions and
setuptools' vendored notices. The generated guide links exact-version sources,
including MPL-covered certifi and setuptools material. The existing Windows ZIP
is unchanged; new source documentation is not claimed to be inside that old ZIP.

## Moon imagery and official names

November 20 source review: selected NASA/USGS/JPL reuse guidance was rechecked.
See docs/release/scientific-asset-review.md and scientific-assets.json for exact
scope, hashes and remaining findings. November 25 label preparation now honors
the declared UTF-8 encoding and independently matches all 9,085 source records.
This corrects 406 official name fields and related text in 856 features without
changing coordinates, official identifiers or clean-name aliases. Original raw
sources and old Windows candidates are preserved. This is a documented derivative
correction, not new official nomenclature or a new data retrieval.

- NASA Scientific Visualization Studio, CGI Moon Kit, ID 4720:
  https://svs.gsfc.nasa.gov/4720/
  Credit NASA's Scientific Visualization Studio / Ernie Wright; imagery derives
  from Lunar Reconnaissance Orbiter observations. SSV's moon_color_8k.webp is an
  optimized derivative, not terrain or unprocessed measurement data.
- NASA SVS describes its material as public domain unless otherwise noted:
  https://svs.gsfc.nasa.gov/help/
  NASA's media-use guidance also applies:
  https://www.nasa.gov/nasa-brand-center/images-and-media/
  No endorsement or NASA branding rights are claimed.
- Gazetteer of Planetary Nomenclature, IAU Working Group for Planetary System
  Nomenclature (WGPSN), maintained by USGS:
  https://planetarynames.wr.usgs.gov/
  Official names and feature records are converted to moon_iau_features.geojson.
  The Gazetteer's public-domain statement and citation guidance are at
  https://planetarynames.wr.usgs.gov/Page/FAQ
  User pins are not IAU-approved names.

The existing source review found a documented reuse basis for these selected
Moon assets. Exact regeneration/download-date evidence is incomplete; this
review date is not their retrieval date. The source project's
docs/assets/moon-assets.md documents preparation and attribution, and
docs/release/source-use-review-2026-10-02.md records evidence and local hashes.
Raw source images/shapefiles stay out of Git and the proposed application bundle.

## Scientific data, constants and reference fixtures

November 18 family-test additions:
- public/assets/data/asteroid-references-v1.json contains only 18 allowlisted
  numeric public JPL Horizons state vectors dated 2026-08-03T19:18:11+00:00,
  with canonical public names and explicit fixed-reference metadata. It is not
  the owner's database or a current ephemeris. No private notes/names are exported.
  Credit NASA/JPL Solar System Dynamics, Horizons. Original retrieval time is
  unavailable, not invented. The current SSD FAQ, checked November 18, states
  its data are public domain and permission is not required, asks for source
  citation, and disclaims endorsement: https://ssd.jpl.nasa.gov/faq.html
  This updates the earlier review's JPL publication question for this selected
  numerical reference scope; it does not resolve unrelated release obligations.
- The optional desktop satellite layer requests CelesTrak GP CSV/OMM on demand,
  cached locally and propagated using the existing python-sgp4/WGS-72 library.
  No satellite response/cache is distributed in the ZIP. Credit CelesTrak;
  follow https://celestrak.org/usage-policy.php (updated November 16, reviewed
  November 18), including compressed CSV, two-hour GP intervals and stopping
  machine queries on non-200 responses. Local synthetic fixtures are not live data.
  These public sources are not relabeled as SSV-authored Apache-2.0 content.

- NASA/JPL Solar System Dynamics approximate planetary elements:
  https://ssd.jpl.nasa.gov/planets/approx_pos.html
  This credit covers the upstream numerical tables, including those embedded
  in SSV's approximate-model source, not a claim that JPL authored SSV code.
- Horizons and SBDB: https://ssd.jpl.nasa.gov/horizons/ and
  https://ssd-api.jpl.nasa.gov/doc/
  backend/tests/fixtures/de440s_horizons_reference.json contains captured JPL
  responses, not invented test data. Keep its recorded retrieval epoch/source.
- DE440s: https://ssd.jpl.nasa.gov/planets/eph_export.html
  Kernels are local optional data, excluded from this distribution work.
  The desktop now includes a 7,562-byte derived fixed-epoch Moon/Earth reference
  (public/assets/data/moon-reference-v1.json), not a kernel or SPICE Toolkit.
  Reference UTC: 2024-12-31T23:58:50.816085+00:00; evaluation uses JD(TDB)
  2460676.5 through SSV's existing validated local DE440s provider.
  Credit NASA/JPL Solar System Dynamics and NAIF kernel distribution;
  Park et al. (2021), The JPL Planetary and Lunar Ephemerides DE440 and DE441,
  doi:10.3847/1538-3881/abd414.
  NAIF use rules and attribution guidance, reviewed November 17, 2026:
  https://naif.jpl.nasa.gov/naif/rules.html
  https://naif.jpl.nasa.gov/naif/credit.html
  These are the source-use basis for this numerical derivative, not blanket
  clearance for Horizons API data, other assets or the complete application.
  The reference is not a current ephemeris, remote sync or Apache-licensed
  upstream dataset. Original kernel retrieval time is unknown and recorded null.
- CelesTrak GP/OMM and SATCAT: https://celestrak.org/NORAD/documentation/gp-data-formats.php
  and https://celestrak.org/satcat/
  Cached records/element sets are excluded from the proposed source export.
- Six legacy nearby-star illustrations retain historical SIMBAD/Gaia/Exoplanet
  Archive source claims and credits, not authenticated catalog rows. New and
  cached records now disclose unknown epochs, missing retrieval history and
  nonphysical markers/planet offsets; see docs/release/legacy-stellar-disclosures.md.
  The separate Gaia importer test CSV is explicitly synthetic, not a Gaia extract.

The current SSD FAQ resolves the earlier publication-permission question for the
selected numerical tables, reference JSON and Horizons fixture: cite NASA/JPL SSD,
identify modifications and do not imply endorsement. Unknown original retrieval
dates remain unknown. This does not waive API use rules or certify accuracy.
The six legacy Alpha Centauri/Proxima records now disclose their limitations;
missing original rows/epochs/terms have not been recovered or certified. The
November 20 CDS/ESA policy checks were unavailable; the ESA HTTP 451 response was
not circumvented. The CelesTrak policy-page check timed out and was not retried.
No CelesTrak cache or Gaia extract is included in the proposed GitHub/Windows files;
hosted-catalog redistribution remains a separate question. Public access and safe
request pacing alone are not blanket permission. None of this relabels data Apache.

## Private and generated material

Do not distribute owner databases, browser profiles, pins, backups, private
drafts, credentials, logs, environments, node_modules or raw datasets.
No owner data has been deliberately copied into these license documents.
Ignored files and tests passing are not proof that Git history is safe to publish.
