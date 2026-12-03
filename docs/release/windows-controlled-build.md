# Controlled Windows build

Build: October 30, 2026. Follow-up validation: November 10, 2026 (some evidence timestamps are November 11 UTC). **Local unsigned rehearsal only.**
No release, installer, account, purchase, commit or deployment was performed.

## Outcome

The new candidate excludes 44 unrelated tools-directory DLLs without deleting
files from a completed bundle. It starts with an empty profile, renders the Moon
from an explicitly copied local cache, preserves synthetic saved places across a
full restart, and exits normally. No renderer or astronomical calculation changed.

The October 12 package and owner science database remain byte-identical. Existing
personal profiles were not opened; all smoke tests use separate project-local
profiles. No provider refresh was requested. This is not a clean-Windows test.

## Exact candidate

~~~text
pilot-data/desktop-builds/windows-20261030-controlled-c/
  Star-System-Viewer.zip
  build-policy.json
  native-source-policy.json
  dist/Star-System-Viewer/Star-System-Viewer.exe
~~~

- ZIP: 34,596,211 bytes.
- ZIP SHA-256: `0be625ac76c8d47d5c6480a1c03248bcdde21094f9e78003211a5a374751d550`.
- EXE SHA-256: `c4b7ad60fb48a87c6e1310e6495d8244fc7763004ce03e980838dd7714042888`.
- Manifest: 163 files, 83,034,577 bytes; excludes the manifest itself.
- Native source policy: 1 generated executable, 27 recorded Python-runtime files,
  33 byte-verified installed-distribution files. No system-UCRT exception used.
- Offline audit: 1,114 embedded Python modules, 792 verified dependency modules,
  154 collected entries, 61 native files and 80 notice files.
- VC runtime candidates: 3, down from 47 in the preserved old package. Two come
  from the selected Python runtime and one from NumPy. Their review remains open.

The package's READ-ME.md is the October 30 build input; these follow-up notes do
not rewrite that immutable artifact. New builds include the updated source guide.

## Implementation

`backend/app/windows_build_policy.py` centralizes the build environment and native
source check. PyInstaller runs with Python isolated mode and only the selected
interpreter/runtime plus Windows System32/root on PATH. Inherited Python and
PyInstaller overrides are removed in the child environment, not from the owner's
shell. Temporary files and tool cache live inside the new build directory.

`backend/app/desktop_packaging.py` records that policy, freezes the app, audits
actual collected sources and blocks ZIP creation for an unexpected native source.
It does not remove arbitrary API-set or VC DLLs after collection. Known installed
bytes are provenance evidence, not authenticated upstream redistribution terms.

The first controlled candidates exposed a runtime-specific startup problem: this
development Python's SSL constructor requires `codex-rejected-cas.pem`, which
PyInstaller had not copied. The failure occurred while constructing the HTTPS
client, before making a request. Candidate C preserves that input unchanged:
906 bytes, TRUSTED CERTIFICATE label, SHA-256
`c916ce1b14ed8ca69e9b5c9fab22799a900dd610d6d4ec9b1347f4fd48e53718`.

The builder bounds and validates the input, rejects private keys and extraneous
text, and checks exact packaged bytes. OpenSSL trust/reject attributes are not
rewritten. No SSL hook is removed and certificate verification is not disabled.
An ordinary unmodified Python runtime has no requirement for this extra file.
This development-runtime input is explicitly marked `needs_review`, not approved
for redistribution. Runtime bytes differ from October 12 despite the same declared
Python version; this is not a fresh-environment or reproducible-build claim.

`backend/app/desktop.py` now preserves startup/runtime exception tracebacks in the
private profile log before detaching its handler. No diagnostics are uploaded.

The rehearsal launcher now refuses occupied test ports and starts hidden. If
CloseMainWindow cannot find the hidden window, it finds only its exact child PID's
SSV window and sends a normal WM_CLOSE. It never force-kills another process.
New regression tests exercise each occupied-port rejection before app startup.

## Validation results

| Check | Result |
| --- | --- |
| Full Python suite | 842 passed in 40.03 seconds |
| Standalone JavaScript suite | 76 passed |
| React search/simulation suite | 9 passed |
| Translation assets, TypeScript and production build | Passed |
| Existing Vite warning | 700.83 kB main chunk, 192.27 kB gzip; 500 kB threshold unchanged |
| Python dependency consistency | No broken requirements |
| Offline artifact audit | Completed, exit 2: outstanding native review, not clearance |
| Fresh profile without science-cache import | Nine approximate body display states; startup and normal exit 0 |
| Copied-cache profile | Earth/Mare Tranquillitatis search, lunar right-drag, normal exit 0 |
| Same profile reopened | Exact bookmark/pin equality; lunar coordinates 8.5 degrees N, 31.4 degrees E; exit 0 |
| Authenticated health/readiness | HTTP 200; unauthenticated health 401; remote sync 403 |
| Clock and backups | Pause/resume, IndexedDB JSON round trip, invalid/conflicting/empty imports passed |
| Navigation isolation | Internal About works; foreign navigation rejected |
| Observed page failures/external page-data requests | None during the smoke checks |
| Preserved artifacts | All 200 old and 163 new manifest files verified; both ZIP checksums unchanged |
| Owner cache | SHA-256 unchanged: `1d117bf8cf829a98c70aa8fdbf6532fe270041a9da1c911a2ca874ce76d449c7` |
| Test listeners | Ports 8766 and 9335 closed after each completed launcher run |

Moon and Earth screenshots were inspected. Moon animation callback intervals:
first run 141 samples, median/p95 5.6/5.6 ms; restart 138 samples, 5.6/5.7 ms.
These are callback intervals in a focus-emulated test session, **not GPU FPS** or
a benchmark promise for another computer. Dense labels remain an existing UI limit.
Mouse events were injected through the real local WebView2 test interface, not
human input. Native Open/Save dialogs were not tested.

Failed attempts are retained, not hidden: candidates A/debug/B failed because the
runtime PEM was missing. October 30's first candidate-C Moon attempt hit the old
test process and is not valid evidence. November 10 reruns above are valid. The
initial Python run had 840 passes and two newly added test failures because they
selected restricted legacy Windows PowerShell. Selecting the already available
development shell fixed the test setup; no execution policy was changed. The full
842-test rerun passed, with the earlier failure log preserved.

## Reproduce

From the project root, run the launcher in one PowerShell terminal and the smoke
test in another after it reports the child PID. Use NEW test-profile names for
first runs. Never point the test at a personal profile or an occupied test port.

~~~powershell
.\scripts\packaged-desktop-rehearsal.ps1 -Package 'pilot-data/desktop-builds/windows-20261030-controlled-c/dist/Star-System-Viewer' -Profile 'pilot-data/desktop-rehearsals/my-new-moon-test' -ImportCache 'backend/sol_system_viewer.sqlite3'
~~~

~~~powershell
node scripts/desktop-smoke.mjs pilot-data/desktop-rehearsals/my-new-moon-test --moon
~~~

The cache import reads the source and copies into a new destination; it does not
transfer private saved places. For restart testing, wait for exit 0, remove only
that test profile's `close-request` marker, rerun the launcher with the same
profile/port and WITHOUT `-ImportCache`, then run the smoke command with
`--reopen --moon`. Keep the rest of the profile intact. Omit both cache import and
`--moon` for an empty-profile first run. This harness hides its window and uses a
test-only loopback debug port; it is not the ordinary user launcher.

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
.\backend\.venv\Scripts\python.exe -m pip check
$tests = @(Get-ChildItem scripts -Filter '*.test.mjs' | Where-Object { (Get-Content $_.FullName -Raw).Contains('node:test') } | ForEach-Object FullName)
node --test @tests
pnpm --dir frontend run test
pnpm --dir frontend run build
~~~

Audit reproduction uses the [existing offline audit command](windows-runtime-review.md#reproduce)
with candidate C as `--build` and a new output directory. Expected exit 2 keeps
review gates open. It is not a request to contact providers or download binaries.

Ignored evidence is in `pilot-data/release-review/controlled-windows-20261030/`
and `pilot-data/release-review/controlled-windows-20261110/`. The latter retains
the final suite/build logs, first/reopen launcher and smoke logs, fresh artifact
audit and preservation.json. Screenshots and synthetic backups are in
`pilot-data/desktop-rehearsals/controlled-20261110-moon-c/`; the no-cache profile
is `controlled-20261110-empty-c/`. These are local evidence, not release contents.

## Remaining gates

November 17 follow-up: [native wheel verification](windows-native-sources.md)
now covers all 33 package-carried native files and 33 original notice files.
The selected development Python remains unverified as a release distribution;
the next build uses a separate upstream runtime, not a modified copy of this ZIP.

- Exact upstream provenance/redistribution evidence for the remaining VC runtimes,
  Python-native/OpenSSL components, NumPy/OpenBLAS and WebBrowserInterop.
- Review of the selected development Python and its runtime-specific TLS input.
- Existing source/asset redistribution, human-language review and owner approval.
- Deferred clean-laptop and native Open/Save dialog testing; no signed installer.
- Astronomy limitations are unchanged: approximate default with the Earth-Moon
  barycenter compatibility alias, and cached Moon/other supplemental positions.
  Offline packaging does not turn these into live high-precision ephemerides.

Next bounded task: finish the remaining native-runtime provenance and
redistribution evidence review against this exact candidate before preparing a
public Windows release. Source-only alpha review remains a separate option.
