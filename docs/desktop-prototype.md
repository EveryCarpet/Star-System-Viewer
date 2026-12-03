# Windows desktop prototype

The October 12 [standalone Windows package](desktop-package.md) now bundles
Python and has its own [validation record](desktop-package-validation.md).
This document describes the original source-mode launch path, which still works.

Implemented October 11-12, 2026. SSV can open in its own Windows window without
Docker, a separate browser tab or a manually started server. This is a
**source-mode prototype**, not a standalone executable, installer, signed release
or published GitHub download. SSV-authored code is now Apache-2.0
(owner choice, October 26); third-party terms and release checks remain separate.

## Start on this machine

Double-click `Start-SSV-Desktop.cmd` in the project root. The launcher checks its
Python environment and desktop dependencies before opening the window. Closing
the window stops its local backend; another ordinary SSV/browser server is not
stopped. An occupied port produces an error rather than moving saved places to
a different origin.

For a new source checkout, install Python 3.11 or newer, then run
`Setup-SSV-Desktop.cmd` once. Setup creates/reuses `backend/.venv` and installs
the recorded dependencies, which requires package-index access. The desktop
dependencies are already installed in this developer checkout.

Windows also needs .NET Framework 4.6.2 or newer and Microsoft's Edge WebView2
Runtime. Startup checks for them, never silently selects Internet Explorer and
does not download a runtime. An old runtime that passes detection is not a
security recommendation: use a supported, updated Windows/WebView2 installation.
Managed school machines require their normal IT approval.

Sources: [pywebview engines](https://pywebview.flowrl.com/guide/web_engine.html),
[Microsoft WebView2 distribution](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution).

## Local data and optional cache import

The default private profile is `pilot-data/desktop/`, inside this local project,
outside cloud storage and excluded from Git. It contains:

- `profile.json`: fixed origin `http://127.0.0.1:8765` and profile version.
- `science.sqlite3`: separate scientific cache, never the owner's source database.
- `webview/`: persistent WebView2 profile, including IndexedDB saved places.
- `desktop.log`: bounded diagnostic log, one 256 KB rotation.

Keep the folder private. Do not delete it as a troubleshooting shortcut. An app
profile is not automatically the same as an existing Chrome/Edge browser profile.
Use **Saved places > Export** in the old viewer, then import the JSON in the new
window to move pins/bookmarks. This does not upload them. Back up exported JSON;
copying a running WebView2 profile is not a supported migration.

A new profile without a science cache still shows the locally calculated Sun and
eight planetary display states. Moon and supplemental objects need an existing
cache; they are not invented. To copy the owner's existing cache into a **new**
default profile, run these commands from the project root in PowerShell.
The module lives in `backend`; the commands enter that folder temporarily:

```powershell
Push-Location backend
try {
  .\.venv\Scripts\python.exe -m app.desktop --import-cache .\sol_system_viewer.sqlite3
} finally {
  Pop-Location
}
```

Run the import only once, before the destination cache exists. It validates and
copies the source read-only, refuses overwrite and leaves the original cache
untouched. On later launches use the ordinary desktop launcher without
`--import-cache`. If this development session already prepared the default
profile, no manual import is needed.

Advanced options `--profile`, `--port` and `--import-cache` are available through
`app.desktop`. A profile cannot silently change its port: IndexedDB is
origin-specific. Migrate using saved-place JSON instead. OneDrive paths are
rejected. Future packaged builds need a stable local application-data directory
and an explicit migration path from this source-mode profile.

## Astronomy and network behavior

The shell reuses the existing backend-served viewer, not the separate React
viewer. No renderer or astronomy algorithms were changed.

- The existing NASA/JPL approximate provider remains selected, with its
  documented 1800-2050 range, UTC-based calculation and Earth-Moon-barycenter
  compatibility alias. This is not DE440, TDB conversion or a precision upgrade.
- Initial local states preserve provider, target, heliocentric origin, frame,
  kilometers and source limitations. No velocities or Moon states are fabricated.
- Empty-cache startup constructs display metadata in memory. It does not write
  a fake successful sync. The legacy required per-object
  `last_synced_at_utc` field records local snapshot construction time in this case,
  **not upstream ingestion**; source notes explain that compatibility limitation.
- Imported supplemental positions retain their existing cache provenance and
  age. They do not become new observations merely because the app was opened.
- Desktop runs read-only with usage counters disabled. Remote sync/refresh and
  the legacy satellite overlay are disabled. Cached catalog inspection remains
  available when imported data supports it. Existing provider cooldowns and
  stop/recovery safeguards were not weakened.
- Optional lunar assets use existing local files and existing missing-asset
  behavior. Nothing downloads astronomy assets or kernels on launch.
- The new desktop notice has an English fallback. Some inherited read-only
  messages still say public/pilot; translation/copy polish remains unfinished.

See [provider selection](astronomy/provider-selection.md) and
[catalog refresh safety](release/catalog-refresh-safety.md).

## Local security boundary

The backend listens only on IPv4 loopback. A one-use random launch URL sets an
HttpOnly, SameSite=Strict session cookie; the session secret rotates on restart.
Other unauthenticated browsers get HTTP 401, and foreign Origin/Host requests
are rejected. This protects against ordinary cross-site requests, not malware
already running as the same Windows user.

The embedded window permits same-origin app navigation. User-initiated HTTPS
links open in the system browser; file, script and foreign embedded navigation
are blocked. No custom privileged JavaScript-to-Python API is exposed. Export
downloads are enabled for private JSON backups. There is no auto-updater, account,
telemetry service or external deployment.

This is a tested local prototype, not a completed desktop security audit.

## Dependencies and code

The additional optional top-level dependency is `pywebview==6.2.1`.
`backend/requirements-desktop.txt` records its Windows dependency closure:
pythonnet 3.2.1, clr_loader 0.3.1, cffi 2.1.1, pycparser 3.11,
bottle 0.13.4 and proxy_tools 0.1.0, over the existing pilot requirements.
The original source-mode slice added no PyInstaller, ephemeris library or kernel.
The later packaging tools are recorded separately in requirements-desktop-build.txt;
they do not introduce a new astronomical model or downloaded kernel.

`backend/app/desktop.py` owns the native window/navigation/runtime checks.
`desktop_runtime.py` owns the authenticated service, profile, cache import and
offline initial catalog. `public/assets/js/pilot-client.mjs` only adds the
desktop-mode notice branch; ordinary browser behavior is unchanged.

Windows dependency/runtime license notices need their own packaging review.
The existing Linux image's notice inventory does not cover a Windows executable.

## Validation

The development-machine validation after implementation passed:

- Python: **692 passed**, including 28 desktop test cases; baseline was 664.
- Standalone JavaScript: **76 passed**.
- React tests: **9 passed**.
- `pip check`: no broken requirements.
- Production build passed. The existing 700.83 KB main-JavaScript / 500 KB
  advisory remains visible; this task neither split bundles nor hid the warning.

Repeat from the project root:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
.\backend\.venv\Scripts\python.exe -m pip check
$tests = Get-ChildItem -LiteralPath scripts -Filter '*.test.mjs' |
  Where-Object { $_.Name -notmatch 'browser|release-http' } |
  ForEach-Object { $_.FullName }
node --test $tests
pnpm --dir frontend run test
pnpm --dir frontend run build
```

The browser/release-HTTP harnesses excluded above require their documented
servers; they are not standalone unit tests. No configured formatter/linter is
available. This desktop task does not re-certify the older Docker artifact.

Real native WebView2 rehearsals used isolated profiles under the ignored
`pilot-data/desktop-rehearsals/` directory, not the owner's personal saved places.
Empty-cache and copied-cache runs passed authenticated health/readiness,
read-only behavior, Earth search, clock pause/resume, private JSON round-trip,
internal navigation, rejected foreign navigation and no uncaught page errors.
Full process restart retained a bookmark and a synthetic lunar pin at exactly
8.5 degrees latitude, 31.4 degrees east longitude. Copied-cache runs also tested
Mare Tranquillitatis search and right-drag lunar rendering; screenshots were
inspected. No external page requests occurred during the test and the host
blocked non-loopback backend connections.

The October 12 repeat passed first launch and full restart again with 144/138
frame-callback samples. Both runs shut down their window and backend cleanly.
These and the earlier 137/140-sample lunar rehearsals had roughly 5.6 ms
median/p95 on this machine. These are event-loop observations, **not a GPU FPS
benchmark or performance promise**. The source science database's SHA-256 stayed
unchanged after copy-based rehearsals.

For another rehearsal, choose a new test profile and run in two PowerShell windows:

```powershell
# Window 1; omitting --import-cache exercises the nine-body empty-cache start.
.\backend\.venv\Scripts\python.exe scripts/desktop-rehearsal-host.py --profile pilot-data/desktop-rehearsals/manual-check --port 8766 --import-cache backend/sol_system_viewer.sqlite3
# Window 2; omit --moon if the cache was not imported.
node scripts/desktop-smoke.mjs pilot-data/desktop-rehearsals/manual-check --moon
```

The smoke harness closes only its isolated window. To test a complete restart,
after that host exits remove only this profile's `close-request` file, restart
the host with the same profile/port but **without** `--import-cache`, and rerun
the smoke script with `--reopen --moon`. The harness enables CDP on loopback
port 9335 for testing; normal desktop startup does not.

Native operating-system Save/Open dialogs have not received a manual end-to-end
click test. JSON import/export logic and real IndexedDB persistence were tested.
A clean machine without development tools, upgrade migration, school restrictions,
runtime installation and Windows signing remain unverified.

## Packaging follow-up

The local standalone package and synthetic private-data migration are now tested.
A true clean-machine run and manual native backup dialogs remain open. Do not publish
it until artifact/data rights, dependency notices and the owner's license choice
are resolved. See [the alpha release plan](release/open-source-alpha-plan.md).
