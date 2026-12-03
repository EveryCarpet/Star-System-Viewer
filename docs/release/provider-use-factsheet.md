# SSV provider-use factsheet

Checked against the working tree on **2026-10-06**. Optional factual supplement to
the [unsent clarification requests](provider-permission-drafts.md), not a license
opinion or a claim of provider approval. Contains no private contact details.

## Proposed pilot boundary

Star System Viewer is an independent civilian educational prototype, currently
local only. The proposed first release is one backend-served website with a shared
SQLite cache. The active pages are /viewer, /catalog and /about. The secondary
React application is not part of the rehearsed image. There is no public preview
URL, committed launch date, established user count or claimed nonprofit status.

The first request proposes free browser access. Paid features, donations,
installers, bulk archives and kernel distribution are separate future scope,
requiring owner review and any applicable source clarification. This factsheet
does not authorize deploying or refreshing data.

## Data visible to a visitor

| Source/use | Current server behavior in public mode |
| --- | --- |
| JPL Table 1 approximate model | /api/simulation/state calculates time-selected states offline; /api/orbits samples supported local trajectories. Origin is Sun center, frame J2000 ecliptic, positions km. The adapter labels its direct JD(UTC) use and does not invent velocities. Valid range is 1800-2050; Earth is explicitly an Earth-Moon-barycenter compatibility alias. |
| Cached Horizons-derived snapshot | /api/objects and /api/objects/{object_id} expose the stored vectors and provenance at their stored epochs, not a fresh upstream measurement. The wider object collection also includes other sources; it is not all attributed to JPL. |
| SBDB and remote supplemental trails | SBDB's legacy public route is blocked. Remote supplemental trail requests are disabled. They are not visitor-triggered cache fills. |
| DE440s | Development opt-in only, not the default provider or a bundled kernel in this pilot image. |
| CelesTrak SATCAT | /api/public-catalog serves paginated local search and records, including retained source columns in raw_fields. Values have parser whitespace/empty-value normalization; these are not exact original CSV bytes. Pagination does not prevent retrieving the metadata across requests. |
| CelesTrak GP | OMM-keyword JSON is validated and cached on the server. /api/public-catalog/{id}/state returns locally propagated position/velocity and up to 73 trajectory points, plus source/epoch metadata. There is no current public raw-OMM or database-download route. |
| Private user places | Browser IndexedDB only by default, with user-directed JSON export/import. Not part of provider datasets, server backups or outreach attachments. |

Public API metadata is a form of downstream data exposure even when described as
an internal browser endpoint. Original JPL response-cache bytes are not served
as a raw-response API. No real cache or screenshot is attached to a provider
request without owner approval.

Earth-orbit inspection uses Earth-centered TEME positions in km and velocities
in km/s, with UTC and SGP4/WGS-72. It is not heliocentric or Earth-fixed.
Source epochs and ingestion times are distinct. Requests more than seven days
from the element epoch yield no position; that application cutoff is not a
seven-day accuracy warranty. Covariance is unavailable. Missing/withheld,
non-Earth, docked/landed and decayed records are not given fabricated trajectories.
The interface is not for operational navigation or collision avoidance.

## Request behavior and remaining gaps

Public mode blocks refresh POSTs and the legacy live satellite/SBDB GET routes.
It does not bootstrap an empty cache remotely, and visitors cannot trigger a
cache miss to call an upstream API. Rendering and clock changes calculate locally.
There is no production refresh scheduler.

| Owner-side path | Implemented safeguards | Limits not to conceal |
| --- | --- | --- |
| Horizons / SBDB | Shared SQLite request lease, fixed endpoints, application/version/contact User-Agent, expected signature/version checks, exact-query original-response cache, persistent stop/backoff and manual recovery | Coordination covers one database, not independent hosts. Cache TTL 24 hours and 1-second pacing are application settings, not provider-approved refresh schedules. Real operator contact is still unconfigured. The separate manual reference-capture tool is not covered. |
| SATCAT / selected GP | Shared persistent guard; exact HTTP 200; redirects refused; first failure stops requests; 12-hour SATCAT directory checks skip unchanged/older CSV revisions; 2-hour per-object GP minimum and 2-second inter-object pacing | New SATCAT downloads must match the directory timestamp and byte count. This is modification-time consistency, not a content signature; live CSV matching has not been tested. No conditional-GET/304 path. |
| Legacy owner TLE sample | Same guard/transport as SATCAT and selected GP; six allowlisted groups, persistent 2-hour per-group reuse, shared 2-second GP pacing, 4 MiB response cap per group; ownership read only from local SATCAT | Still blocked publicly. TLE format, source-element age and approximate frame-overlay limitations remain. Missing local ownership stays unknown. No live group download was needed to test this change. |

Ordinary owner mode is not equivalent to public mode: its visible catalog page
can initiate a due metadata refresh during an hourly check, and an empty owner
cache can try Horizons bootstrap subject to its contact/guard checks. Do not
describe all SSV modes as manual-only, or leave owner mode publicly accessible.
No authorized unattended production refresh has been configured.

The [CelesTrak policy](https://celestrak.org/usage-policy.php) calls for
update-aware, needed downloads and provides directory guidance. The directory-first
SATCAT adapter is now implemented and tested offline; directory checks themselves
are no more frequent than 12 hours, below the once-per-hour policy ceiling.
One 106-byte directory response was inspected once, without fetching the CSV/GP.
The full live consistency path remains unverified. No scheduler or source-use
approval follows from this engineering change.
The [JPL API policy](https://ssd-api.jpl.nasa.gov/doc/) is a separate access
boundary; caching alone does not settle website-publication questions.

## Rehearsal evidence, not live coverage

The [October 5-6 Linux rehearsal](../public-pilot-validation.md) used the existing
local seed: 60 mixed-source objects, 70,580 SATCAT records and one cached ISS OMM.
SATCAT includes history and non-Earth entries; it is not 70,580 current spacecraft
or tracks. The natural-vector cache epoch was August 3, 2026; the ISS element epoch
was September 4, 2026. Dates were not refreshed to make the demonstration look live.
Current stale-ISS requests returned unavailable; historical propagation was tested.

The image passed strict runtime packaging, HTTP/browser tests, offline empty-cache
startup, restart and backup/restore. Notice inventory is evidence, not legal
clearance. No traffic forecast or deployment-capacity promise follows from these
tests. The October 5 image includes the directory-first SATCAT and guarded
legacy-group implementations, with a separate network-disabled synthetic Linux
check of their request/cache behavior. Final browser-restart persistence and
cleanup passed October 6. None of these checks downloaded live astronomy data.
Recheck any feature, provider setting or source change before sending an
updated description.

## Maintainer traceability

All paths below are relative to the project, not public URLs:

- backend/app/main.py and backend/app/pilot_policy.py: public routes and restrictions.
- backend/app/services/approximate_ephemeris_provider.py: approximate provenance.
- backend/app/services/jpl_api_client.py and jpl_request_store.py: JPL request/cache guard.
- backend/app/public_catalog_api.py: catalog endpoint surface and paging.
- backend/app/services/public_catalog_provider.py: retained SATCAT fields and GP format.
- backend/app/services/public_catalog_repository.py and public_catalog_service.py:
  cache, cooldowns, unavailable records and SGP4 inspection.
- backend/app/services/legacy_satellite_cache.py and satellite_layer.py:
  guarded compatibility groups, local ownership and unchanged SGP4 overlay.
- public/assets/catalog/catalog.mjs: owner-only visible-page refresh behavior.
- backend/app/pilot_ops.py: explicit owner refresh, backup and recovery commands.

The [source-use review](source-use-review-2026-10-02.md) also tracks Moon, legacy
stellar and software notices. Answers from JPL/CelesTrak would not clear unrelated
datasets. No branding, language or renderer changes were made for these requests.
