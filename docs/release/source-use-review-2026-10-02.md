# Public-pilot source-use review

**Historical review. November 20 follow-up:** the narrower GitHub/Windows
[scientific-asset review](scientific-asset-review.md) supersedes the JPL publication
permission question below for the selected numerical files, using the current SSD
FAQ. It verifies the local lunar record derivation and identifies a UTF-8 decoding
defect. Historical text below is retained as evidence, not the current release
checklist. Hosted catalog redistribution and the six legacy stellar records remain
separate questions.

Reviewed 2026-10-02. Scope: the backend-served /viewer, /catalog, /about,
the Docker runtime assets, and the previously rehearsed public SQLite seed.
This is a source/implementation review, not legal advice, a permission grant,
or certification that SSV is ready to publish.

**Decision: keep the public-release gate open.** Moon reuse guidance was found;
JPL permission, CelesTrak redistribution scope, existing stellar-data provenance,
and refresh-policy compliance need resolution. Nothing was sent to a provider.
See [unsent clarification drafts](provider-permission-drafts.md).

**October 4 outreach follow-up:** official JPL/CelesTrak policy and contact pages
were rechecked, and both unsent requests were corrected against the current code.
The [technical factsheet](provider-use-factsheet.md) distinguishes public JSON
exposure from private caches, current website scope from future distribution,
and implemented request guards from remaining policy work. Sender identity and
explicit send approval are still required; no message or form was submitted.

**October 4 local / October 5 UTC implementation follow-up:** SATCAT refresh now
checks the small source directory before downloading the CSV, retains the 12-hour
minimum for checks themselves, and skips unchanged/older revisions. New downloads
must match directory timestamp/size and any failure stops further requests.
See [implementation, tests and remaining limits](catalog-refresh-safety.md).
One HTTP-200 directory response (106 bytes) was inspected; no full catalog/GP was
downloaded and no permission request was sent. This addresses update detection,
not source-use clearance or full live provider verification.

## What would actually be published

| Component | Current distribution/use | Review result |
| --- | --- | --- |
| NASA SVS CGI Moon Kit 4720 | Optimized WebP delivered to browsers; raw TIFF excluded | Reuse basis documented below; existing NASA SVS/Ernie Wright credit retained |
| USGS/IAU lunar Gazetteer | 9,085-feature GeoJSON delivered to browsers | Gazetteer FAQ explicitly permits reuse; retain authority, feature IDs and original names |
| JPL approximate model | Table 1 constants in Python; locally computed positions returned by API | Publication-permission question remains open; "public technical data" is not a license identifier |
| JPL Horizons | Cached numerical vectors, source epochs and metadata in SQLite/API | Same permission gate; no visitor-triggered upstream queries in public mode |
| JPL SBDB | Owner-mode supplemental metadata; legacy public route blocked | Not a live pilot API dependency; policy work required before enabling/refreshing |
| CelesTrak SATCAT/GP | Searchable cached metadata and locally propagated OMM inspection | Download policy verified; downstream website/API redistribution permission not established |
| Existing Alpha Centauri/Proxima placement | Six fixed catalog-derived records, including a system reference point | CDS/SIMBAD ODbL and archive acknowledgements apply; original row/publication provenance incomplete |
| NASA facts/composition summaries | Application-authored summaries with per-record source links | Keep separate from verbatim agency text or agency-certified conclusions |
| DE440s | Development-only; kernel excluded from image and default public operation | Not cleared or introduced as a public distribution by this review |
| New Gaia importer | Offline code/synthetic tests, no runtime catalog connection | No new catalog downloaded; do not confuse this with Gaia-related values already in legacy Proxima records |
| Private pins/bookmarks | Browser IndexedDB and user-directed JSON export | Not in the server seed; not a public data source |

The source fields named license_name/source_license currently include descriptions
such as "NASA/JPL public API output" or "Derived coordinate conversion for local
visualization". Those describe origin or processing, not a verified legal license.
This review does not rewrite cached source originals or silently relicense them.

## Moon: documented reuse basis

[NASA SVS help](https://svs.gsfc.nasa.gov/help/) describes its content as public
domain unless an item states otherwise. The [specific Moon Kit](https://svs.gsfc.nasa.gov/4720/)
credits NASA's Scientific Visualization Studio and visualizer Ernie Wright.
No separate restrictive notice was found for the selected color-map item.
SSV already identifies its image as an optimized derivative and a visualization,
not scientific terrain. The color map includes processing and filled polar areas.

[NASA media guidance](https://www.nasa.gov/nasa-brand-center/images-and-media/)
allows factual educational/informational uses subject to its conditions.
It is not permission to use agency logos as SSV branding, imply endorsement, or
relicense third-party material. A future paid product or promotional campaign
needs its own review; no NASA or other provider logo is added here.

The [Gazetteer FAQ](https://planetarynames.wr.usgs.gov/Page/FAQ) states its data
and images are public domain and offers an IAU WGPSN citation.
Credit the Gazetteer, its IAU authority and USGS maintenance; link the original
feature records. A private user pin is not an IAU-approved name.

### Local file identity

These hashes identify files inspected on October 2, not independent authentication
of a download. No new asset was fetched, regenerated or committed.

| Project-relative path | SHA-256 |
| --- | --- |
| public/assets/moon/textures/moon_color_8k.webp | 7172f96c732face9c187598bf54e3347926ee187e71764ef3d6582a38e0a4e55 |
| public/assets/moon/labels/moon_iau_features.geojson | 468d9f2935424f5c115c7c0eb231471626ee27307c461c7ed088f897e34c6ebb |
| public/assets/moon/source/lroc_color_16bit_srgb_8k.tif | db7808e878b6a55eb409bb231eab8deb477f84b5c9d7396d76ff73e5d54992d9 |
| public/assets/moon/source/MOON_nomenclature_center_pts.zip | f569d887730693f653e46135731d87f7b03bbd02054c1ec0e9e010aec91893e0 |

The GeoJSON records its official source URL and a Python-compatible conversion,
but not a download timestamp or original ZIP hash. It does not prove an exact
reproduction by today's JavaScript prep script. Do not substitute this review date
for a missing retrieval date. Record source bytes, actual retrieval time and
conversion command at the next intentional asset preparation, without overwriting
the current files as part of this review.

## JPL: permission and ingestion gates

The [SSD FAQ](https://ssd.jpl.nasa.gov/faq.html), under the question about publishing
its information on another website, requests permission/contact and prefers direct
links, especially for changing numerical parameters. Consequently this audit does
not infer an unrestricted republication grant from NASA branding or from JPL's
separate image-use policy. Ask SSD about SSV's computed Table 1 output, cached
Horizons vectors, parameter fields and internal public JSON endpoints.

The current [SSD API policy](https://ssd-api.jpl.nasa.gov/doc/) requires restrained
cached use, serial requests, error backoff, an application-specific User-Agent with
contact information, and checking output versions. It prohibits embedding the APIs
in websites. SSV's backend batch cache, rather than browser calls or a transparent
visitor-driven proxy, is a useful boundary, not proof of permission.

The initial October 2 inspection found bare urlopen calls in horizons_ephemeris.py and sbdb.py:
no application/contact header and no signature-version validation. Horizons also
attempts an alternate query after any first-query exception. There is no
cross-process refresh lock. Public routes disable live refresh, but owner commands
are not yet verified against all current policy requirements.
Before production refreshes: configure a real operator contact, centralize request
identity/concurrency, validate provider versions, and implement tested backoff.
Do not invent an email address or enable a refresh scheduler.

**October 3 implementation follow-up:** Horizons/SBDB now use an injected shared
client with configured identity/contact, exact signature/version checks, refusal
of redirects/non-200 results, persistent failure stopping/backoff and a bounded
original-response cache. The alternate-day retry is removed. Tests cover restart,
concurrency, invalid data, operator recovery, prior-snapshot preservation and backup.
See [implementation and limits](jpl-refresh-safety.md) and
[validation record](../public-pilot-validation.md). No live dataset was fetched.
This addresses the listed server/owner-CLI transport gaps, not publication permission.
The separate manual reference-capture script is not migrated or authorized for
production refresh; the old Linux image also predates this implementation.

## CelesTrak: access is not the entire reuse question

The [usage policy](https://celestrak.org/usage-policy.php) sets a two-hour GP update
interval, SATCAT updates once/twice daily, and a stop-and-investigate requirement
for non-200 responses. It does not state a standalone downstream redistribution
license. Seek clarification for SSV's searchable public cache, raw record fields
and calculated trajectories, including possible later donations/paid access.

The initial review found two gaps (remediated in the follow-up linked below):
public_catalog_provider.py uses urlopen's automatic redirect handling and does not
require exactly HTTP 200; pilot_ops.py accumulates errors while continuing its
multi-object loop. Per-object cooldowns do not stop the next object after a failure.
Do not run unattended refreshes until first-error stopping is implemented/tested.

**October 2 implementation follow-up:** the public SATCAT/OMM path now refuses
redirects and non-200 responses, stops its remaining batch at the first failure,
and retains a shared SQLite stop until deliberate terminal recovery. Existing
cooldowns, cache records and local calculations remain.
See [implementation, recovery and scope](catalog-refresh-safety.md) and
[validation results](../public-pilot-validation.md). The legacy owner-only TLE
sample is not migrated; it remains blocked in public mode. This fixes this
specific download-safety gap, not the downstream permission question.

**October 4 update-detection finding:** the SATCAT adapter reads Last-Modified
after retrieval but does not check the provider's directory for a new version
before downloading. The 12-hour minimum therefore does not ensure only one
download per upstream update. Owner-mode visible-page checks can initiate a due
refresh; public mode disables that behavior. The
[current usage guidance](https://celestrak.org/usage-policy.php) and this gap are
disclosed in the outreach factsheet. Before enabling unattended production
refresh, implement/test update-aware retrieval or resolve an acceptable
alternative with the provider. No live test/download or code change was made.

The rehearsed seed has 70,580 catalog records but one OMM record, not 70,580 live
tracks. Its dates remain unchanged. The HTTP API exposes cached provider fields;
calling it "a visualization" does not remove the redistribution question.

## Legacy stellar records

[SIMBAD](https://simbad.cds.unistra.fr/simbad/) identifies ODbL as its license and
requests original scientific references. [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)
distinguishes database distribution, derived databases and produced works.
Notice, share-alike and machine-readable-access provisions can matter; a tiny
excerpt and a full catalog should not be treated as legally identical. Do not
declare all SSV code or the mixed SQLite database ODbL without reviewing that scope.

The [Exoplanet Archive acknowledgement guidance](https://exoplanetarchive.ipac.caltech.edu/docs/acknowledge.html)
requests its standard acknowledgement and the original literature sources; its
current archive paper is Christiansen et al. (2025).
[Gaia DR3 guidance](https://gea.esac.esa.int/archive/documentation/GDR3/Miscellaneous/sec_credit_and_citation_instructions/)
permits use with ESA/Gaia/DPAC credit and specifies publication acknowledgements.

The existing fixed definitions name these services, but do not preserve a complete
original query, retrieval date and per-value literature/source identifier. Their
epoch/proper-motion limits and Proxima planet fixed offsets also need a truthfulness
review before public presentation. This session adds missing credit/license links
to /about; it does not certify those records, resolve ODbL obligations, replace
scientific sources, or start a new stellar map.

## Software notices and distribution boundary

All 19 installed Windows packages named in backend/requirements-pilot.txt had
license files in their installed metadata when inspected locally. This is a notice
inventory, not a complete legal assessment of bundled code. Observed metadata:

| Family | Installed packages |
| --- | --- |
| MIT | annotated-doc, annotated-types, anyio, fastapi, h11, jplephem, pydantic, pydantic_core, sgp4, skyfield, typing-inspection |
| BSD-3-Clause | click, idna, starlette, uvicorn |
| MPL-2.0 | certifi |
| PSF-2.0 | typing_extensions |
| Composite | numpy: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0; multiple vendored notices |
| License text present; metadata label empty | colorama 0.4.6, Windows-only requirement |

Versions remain pinned in the existing requirements file. Preserve complete
upstream notices rather than replacing them with this table or the Credits page.
Audit actual platform wheels, NumPy's bundled libraries, certifi, the Python
runtime and base OS separately for distributed containers/installers.

A fresh offline inspection of the previously built Linux image could not run:
Docker's desktop-linux pipe was absent on October 2. The October 1 operational
rehearsal did not establish complete license compliance. No daemon was started,
package installed or image downloaded during this audit.

**October 3 notice-tooling follow-up:** an offline installed-image collector and
synthetic tests now exist. It exports exact notice bytes with package versions and
hashes, while reporting missing evidence. See [collection workflow and limits](software-notices.md).
The local Docker engine still timed out after a Desktop start attempt, so no new
image was built or inventoried. This does not close the actual-image notice gate.

**October 4 actual-image follow-up:** the engine is now ready. The current Linux
amd64 image was built and the collector ran with no network, exporting 153 notice
files from 19 Python distributions, 87 Debian packages, the Python runtime and
common-license texts, with no collection issues. Every exported hash was verified.
The same image passed restart, backup/recovery and HTTP/browser checks.
See [exact artifact and evidence](../public-pilot-validation.md).
This closes the missing actual-image inventory evidence, not review of all
distribution obligations, scientific-data permissions or any React distribution.

The active pilot ships its existing application JS, not the React build. Publishing
React later requires retaining its own dependency notices. Do not remove license
comments from minified bundles. No project LICENSE exists inside this repository;
no new open-source license is chosen for the owner here. Hosting an application and
publishing its source/container are distinct release decisions.

## Release checklist

- [x] Inventory active upstream sources, static assets and local cache use.
- [x] Document Moon reuse guidance and current file identities.
- [x] Add missing legacy stellar credit links; keep identifiers unchanged in languages.
- [ ] Obtain/record JPL's applicable publication guidance or permission.
- [ ] Clarify CelesTrak downstream public redistribution scope.
- [ ] Fix and test owner refresh policy gaps before refreshing production data.
- [x] Fix/test SATCAT/OMM first-error stopping, redirect refusal and recovery.
- [x] Guard/test Horizons/SBDB identity, version checks, cache, backoff and recovery.
- [x] Add tested SATCAT update detection before automatic production refresh.
- [x] Route legacy owner satellite/track loading through the shared persistent CelesTrak guard and cache (October 5); public activation remains disabled.
- [ ] Verify the live directory/CSV consistency path during an approved, due refresh.
- [ ] Reconstruct/review legacy stellar provenance and required notices.
- [x] Inventory actual Linux release-image notices and verify original export hashes.
- [x] Rehearse the October 5 image containing both recent CelesTrak safeguards; complete recovery/browser-restart/cleanup checks October 6.
- [ ] Finish notice-obligation review for the chosen image and any distributed client.
- [ ] Choose a reviewed release commit; rebuild/rehearse that exact artifact.
- [ ] Finish operator contact/privacy, approved hosting, actual-host and human QA gates.

Records of provider replies should retain date, authorized scope and exact terms,
without putting private correspondence/contact details into public assets.
No permission was requested, granted or inferred by this audit.

**The original next engineering task is complete:** the owner-only JPL safety
follow-up is linked above. The current Linux image and actual-notice rehearsal
also passed on October 4; repeat for the eventual selected release artifact.
Production ingestion/publication still requires the unresolved source-use decisions;
do not invent an operator contact or enable a scheduler.

**October 5 legacy-loader follow-up:** six allowlisted TLE groups now use the
same persisted lease, cooldowns and failure stop as SATCAT/OMM. Nationality
lookup uses only local SATCAT records. Synthetic, restart/backup and isolated
browser tests passed without live dataset downloads. See the latest
[validation record](../public-pilot-validation.md). The prior Linux image predates
both recent ingestion changes and must be rebuilt/rehearsed for release.
These safeguards do not establish public redistribution permission.

**October 6 rehearsal completion:** the newer October 5 image includes both the
directory-first SATCAT adapter and shared legacy-group guard. Its offline,
HTTP/browser, restart, notice and recovery checks passed; saved lunar coordinates
also survived a complete browser process restart. Temporary services are stopped.
This supersedes the older-image caveats above for this exact recorded artifact.
The working tree is still uncommitted. Source-use decisions, notice-obligation
review, operator details and human/actual-host QA remain gates, not inferred
permissions. The next owner action is review of the prepared clarification drafts;
nothing has been sent.
