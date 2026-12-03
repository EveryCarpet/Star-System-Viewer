# Private pins and bookmarks

## What works

The backend-served /viewer and /catalog share a Saved places panel on the same
browser origin. No account, cloud database, annotation API or new dependency is
required. The secondary React viewer is not integrated in this slice.

In /viewer, the **Pins & bookmarks** button beside the camera controls opens and
scrolls to Saved places.

- Place a lunar pin by selecting Place Moon pin, then clicking/tapping the Moon.
- Alternatively enter lunar coordinates with the keyboard.
- Name it, add notes/tags, and select Save privately.
- Open a saved pin to center its lunar location. Click its cyan diamond or label
  to inspect it without recentering. Edit/delete through Saved places.
- Bookmark a selected body, official lunar feature, public catalog record, or
  selected private surface location. Remember UTC is optional; a saved UTC restores
  the clock and pauses. Without it, opening keeps the current inspection time.
- Find saved records in the panel's filter. The main viewer's universal search
  also includes personal pins and bookmarks.
- Viewer and catalog pages share the same library. Catalog records can be
  bookmarked even if no suitable orbit is available.
- Export/import a versioned JSON backup. Imports add new IDs only; identical
  records are skipped, differing records with existing IDs are counted as conflicts
  and leave the local version untouched.

There is no tutorial, account system, cloud sync, public pin publishing, collection
hierarchy, terrain layer or renderer migration in this change.

## Where data lives

IndexedDB database: ssv-personal-workspace, version 1, object store records,
key path id. This is browser storage, NOT the backend SQLite ephemeris cache.

An origin includes scheme, hostname and port. Consequently localhost:8000,
127.0.0.1:8000 and 127.0.0.1:8001 have separate libraries. Keep using the same
address, or export and import to migrate. Different browser profiles are separate
too. Backing up the server does not back up these client-side records.

Saved records survive normal reloads and browser restarts. Browser-data clearing,
private/incognito-session closure, device loss or browser eviction can still remove
them. Strict transaction durability is requested, but an exported backup remains
necessary. Data is not encrypted against someone using the same browser profile.

Saving and editing do not send annotations to the server. Opening a bookmark may
make the normal astronomy requests for its public object ID and selected UTC.
Private pin coordinates, names, notes and tags do not enter those requests or
usage counters. Cross-tab updates use a same-origin BroadcastChannel invalidation
signal; focus refresh also works when that channel is unavailable.

A private saved-place destination opened from /catalog uses /viewer#saved=ID.
The fragment is not sent to the server, and only works in a browser with that
record. Public Share selected object does not serialize a personal pin.
Backups contain private text: share them intentionally, not as routine diagnostics.

## Surface coordinates and display

SurfaceAnnotation fields:
- id, kind = surface_annotation
- body_id, name, notes, tags
- latitude_deg: planetocentric, -90 to +90
- longitude_deg_east: east-positive, -180 inclusive to +180 exclusive
- coordinate_system = planetocentric-east-positive
- surface_model = sphere
- created_at_utc, modified_at_utc

An input longitude of +180 becomes -180. Saved coordinates retain full numeric
precision; a displayed decimal count is not a surveyed-accuracy claim.

Body IDs are generic; only the Moon is navigable/rendered as a surface in this
slice. A validated imported Mars pin is retained and editable, not plotted on the
Moon. There is no invented elevation field.

The normal mapping matches the existing NASA-textured display sphere:
x = cos(latitude) * sin(longitude),
y = sin(latitude),
z = cos(latitude) * cos(longitude).
Screen picking intersects its visible orthographic disc, then applies the inverse
of the existing camera yaw/pitch/roll transform. Panning and zoom alter the screen
projection, not the saved latitude/longitude.

This matches the displayed imagery convention; it does not add accurate lunar
libration, a measured rotational pole, terrain displacement or elevation. See
[Moon assets/orientation notes](assets/moon-assets.md). Pins sit on the display
sphere until a later DEM-based terrain implementation supplies a proper datum.

Cyan diamonds and "Pin:" labels distinguish personal annotations from official
USGS/IAU features. They have an independent visibility toggle. At most 200 on-screen
pins and 25 ordinary pin labels are drawn, with the selected pin prioritized.
Normals are rebuilt on library changes, not read from IndexedDB on every frame.
The existing WebGL/CPU Moon rendering paths are unchanged.

## Bookmarks

A bookmark contains id, kind = bookmark, name, notes, tags, target, optional at_utc,
created_at_utc and modified_at_utc. Targets are typed, never executable URLs:
- body with body_id
- catalog with decimal catalog_id stored as a string, up to 24 digits
- lunar_feature with official Gazetteer feature_id
- surface with body_id and explicit latitude/longitude

A bookmark is not a frozen ephemeris dataset or an exact camera pose. A future
provider/cache update may change its scientific result at the same UTC. Missing
data or unsupported time ranges show an error and retain the bookmark.

## Backup format and safety

Top level:
~~~json
{
  "format": "ssv-personal-workspace",
  "schema_version": 1,
  "exported_at_utc": "2026-09-06T12:00:00.000Z",
  "records": []
}
~~~

Records use the fields above. Timestamps must be actual UTC dates ending in Z.
Unknown fields/versions, arbitrary URL targets, non-finite/out-of-range coordinates,
duplicate IDs and malformed JSON are rejected. All validation occurs before a
write; an import is one atomic IndexedDB transaction.

Limits: 5,000 records and 5 MiB per backup. Writes also enforce that the complete
library remains exportable under those limits. Names are 120 characters, notes
5,000, and tags at most 20 of 40 characters each. The panel renders the first
100 filter matches; narrow the query to find more.

Edits and deletions compare the original record with the current stored version
inside the write transaction. An edit in another tab cannot be silently overwritten.
Deletes require a UI confirmation. Storage denial, quota/transaction failures or
schema-version problems do not reset the database or pretend that an in-memory
draft was saved. The astronomy viewer continues independently.

Schema changes must use an explicit IndexedDB/data-version migration. Do not
delete the existing database to resolve version errors.

## Files and validation

- public/assets/js/workspace-model.mjs: schemas, UTC, limits and merge rules.
- public/assets/js/workspace-store.mjs: IndexedDB transactions and invalidation.
- public/assets/js/surface-coordinates.mjs: display-sphere coordinate conversion.
- public/assets/js/saved-places.mjs and saved-places.css: shared private editor/list.
- backend/app/viewer.py: search, navigation, picking and lightweight pin overlay.
- public/assets/catalog/catalog.mjs and index.html: shared catalog bookmarks.
- scripts/workspace.test.mjs: deterministic model/coordinate tests.
- scripts/saved-places.browser.mjs: real browser storage and interaction tests.

From the project root:

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
node --test scripts/workspace.test.mjs scripts/data-status.test.mjs scripts/simulation-clock.test.mjs scripts/universal-search.test.mjs scripts/lunar-navigation.test.mjs scripts/catalog-view.test.mjs scripts/share-links.test.mjs
pnpm --dir frontend run test
pnpm --dir frontend run build
~~~

The browser test requires an ISOLATED headless Edge profile/CDP on 9225 and a
public-mode test server on 8002. Never point it at a personal browser profile.
After the first run, close and reopen that isolated browser with the same profile,
then run the restart verification:

~~~powershell
node scripts/saved-places.browser.mjs
# Restart the isolated test browser with its same profile before this step.
$env:SSV_WORKSPACE_TEST_PHASE = "reopen"
node scripts/saved-places.browser.mjs
Remove-Item Env:SSV_WORKSPACE_TEST_PHASE
~~~

The deterministic screen-picking tolerance is 1e-9 degrees: it checks arithmetic
round-trip consistency, not real-world placement accuracy. Browser fixtures test
real IndexedDB commit/reopen, edit/delete conflicts, rollback after an injected
write failure, backup restore, input validation, independent marker visibility,
camera interaction, saved UTC, catalog bookmarks, denied storage and no private
note transmission.

References:
- [IndexedDB overview and origin isolation](https://developer.mozilla.org/en-US/docs/Web/API/IndexedDB_API)
- [Transactions, abort/rollback and durability](https://developer.mozilla.org/en-US/docs/Web/API/IDBTransaction)

Next bounded product step: named personal collections using the existing saved
record IDs. Keep collection membership separate from authoritative astronomy data.

## Validation result

Verified locally: 84 backend tests, 36 shared JavaScript tests, eight React tests,
TypeScript/production build, existing public-pilot browser suite, and the new
saved-place browser suite. A separate browser-process restart with the same
isolated profile preserved the exact pin coordinates and bookmarks. No uncaught
JavaScript errors or CSP violations were detected.

The existing secondary React bundle-size warning remains. No formatter/linter
command is configured. These checks are not hardware FPS or large-catalog load
benchmarks. No new dependencies, commits or public deployment were made.
