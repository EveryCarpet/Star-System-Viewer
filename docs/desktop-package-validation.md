# Windows standalone package validation

November 10 follow-up: [controlled candidate C validation](release/windows-controlled-build.md)
records the newer build, exact checksums, Moon/restart tests and remaining gates.
The October 12 evidence below remains historical and its artifact is unchanged.

October 26 follow-up: [full validation, native package migration/restart,
negative import checks and firmware-only VM probe](desktop-acceptance-2026-10-26.md).
The [clean-Windows kit](clean-windows-test.md) is prepared, but a true Windows
guest still has not run. The candidate and its checksum below are unchanged.

Date: October 12, 2026. **Local rehearsal only, not public release approval.**

## Exact candidate

The accepted windowed candidate is:

`pilot-data/desktop-builds/windows-20261012-d/dist/Star-System-Viewer/Star-System-Viewer.exe`

Archive:
`pilot-data/desktop-builds/windows-20261012-d/Star-System-Viewer.zip`

- Windows x64 (PE machine 0x8664), Python 3.12 runtime bundled.
- ZIP size: 35,504,507 bytes.
- ZIP SHA-256: `bccab846720b713bdc8e5005a62d4eecb52159aea7833081bf59bb53a3a8be48`.
- Pre-manifest package inventory: 200 files, 85,081,259 bytes. The manifest
  itself adds one file and is covered by the ZIP checksum, not its own hash.
- All application runtime assets matched the existing validated asset graph.
- No owner database, private profile, raw Moon input, ephemeris kernel, React
  build or test debugging entry point was included.
- The private-data path is independent of the program folder. Packaged defaults
  use LocalAppData; tests override it to stay entirely inside the project.

See [running, building and private-data migration](desktop-package.md).
The existing source-mode launcher remains available and its profile was not
moved or silently adopted by the executable.

## Checks actually run

| Check | Result |
| --- | --- |
| Baseline Python before edits | 692 passed |
| Full Python after edits | 710 passed in 34.26 seconds |
| Standalone JavaScript tests | 76 passed |
| React tests | 9 passed |
| Dependency consistency, `pip check` | No broken requirements |
| Translation asset check + TypeScript + Vite production build | Passed |
| Existing Vite main-bundle advisory | Still 700.83 KB versus 500 KB, not suppressed |
| Package strict asset/hash and private/raw/kernel checks | Passed for candidate d |
| Fresh executable with no cache | Local Sun/eight planetary display states worked |
| Python/Node absent from child PATH; Python environment variables removed | Executable worked |
| Authenticated /health, /ready and viewer | Worked; unrelated unauthenticated request got 401 |
| Remote sync endpoint | Rejected with 403 |
| Clock pause/resume and Earth search/centering | Passed |
| Source-mode saved-place JSON through actual file-input handler | Exact record equality after import |
| Copied-cache Mare Tranquillitatis search and right-drag Moon rendering | Passed |
| Program ZIP extracted into a different directory, same private profile | Reopened successfully |
| Private bookmark and lunar pin after full process restart | Retained, latitude 8.5 / longitude 31.4 east |
| Normal GUI close | Exit code 0; test backend and CDP listeners closed |
| Uncaught page exceptions / external page requests during smoke run | None |

The Moon used the already-existing local cache and local assets. No astronomy
provider was queried and no scientific algorithm, renderer or model was replaced.
The original science cache still has its previously recorded SHA-256:
`1D117BF8CF829A98C70AA8FDBF6532FE270041A9DA1C911A2CA874CE76D449C7`.
Only separate test cache copies and synthetic saved-place backups were used.

The Moon screenshot was inspected. Frame-callback intervals during the two
packaged lunar runs: 142 samples, median/p95 5.6/5.6 ms; relocated reopen,
139 samples, median/p95 5.5/5.7 ms. These are not GPU-FPS measurements or a promise
about another machine. Existing source epochs and cached Moon-position limitations
remain visible; packing an executable does not improve astronomy accuracy.

## Reproduction

Run the ordinary test/build commands in [the source-mode guide](desktop-prototype.md).
Build a NEW candidate directory using [the package guide](desktop-package.md).

For native executable tests, run these in two PowerShell windows from project root
with the project's normal permission policy. Never substitute a personal profile:

```powershell
# First window. Omit ImportCache for a clean nine-body first scene.
.\scripts\packaged-desktop-rehearsal.ps1 -Package 'pilot-data/desktop-builds/windows-20261012-d/dist/Star-System-Viewer' -Profile 'pilot-data/desktop-rehearsals/my-fresh-test' -ImportCache 'backend/sol_system_viewer.sqlite3'

# Second window. Omit --moon when testing an empty cache.
node scripts/desktop-smoke.mjs pilot-data/desktop-rehearsals/my-fresh-test --moon
```

The PowerShell harness opens only the chosen test executable, temporarily removes
Python/Node from the child PATH and enables loopback CDP 9335 through a test-only
environment variable. It closes that exact process normally when the smoke
script writes its close-request sentinel. Normal app launch enables no CDP.

After the host exits, remove only that test profile's close-request file.
Restart with the same profile/port and no ImportCache; use `--reopen --moon`
on the smoke script. For migration into another NEW test profile, add
`--import-json pilot-data/desktop-rehearsals/SOURCE/synthetic-saved-places.json`.
This drives the real file-input handler with CDP; it does **not** manually operate
the native Windows file-picker dialog.

Recorded results/screenshots remain ignored under:

- `pilot-data/desktop-rehearsals/frozen-empty-d/`
- `pilot-data/desktop-rehearsals/frozen-migration-d/`
- `pilot-data/desktop-rehearsals/relocated-package-d/` (extracted program copy).

## Failures caught and corrected

Two early builds were rejected because the upstream Skyfield PyInstaller hook
collected a test kernel even after broad collection was removed from the build
command. The project now overrides that hook with only five small runtime time
tables; package verification still rejects any BSP. Rejected a/b directories are
not release candidates. Diagnostic build c was not the final windowed artifact.

The first process harness started the native GUI with SW_HIDE, leaving no visible
main window for a normal-close test. That harness was corrected to show the
interactive application. Only the exact failed test PIDs were cleaned up;
the final d runs all closed normally. No security setting or user's app was stopped.

PyInstaller still emits analysis warnings for optional/platform-specific modules
and legacy parser tables, including tzdata and pycparser's optional tables.
The exercised paths passed; the warnings are preserved in build.log and are not
proof that every possible optional path works.

## Remaining release gates

- Windows Sandbox is not installed/available here. A fresh Windows VM or another
  machine has **not** been tested. Removing Python from PATH is not equivalent.
- The actual OS Save/Open dialog interaction still needs manual testing. The real
  import event handler, JSON validation and IndexedDB persistence were tested.
- The dependency notice collector inventoried 43 installed build-environment
  distributions plus the Python runtime license. It reported missing shipped
  notice text for `proxy_tools`. Do not invent a license file or call this cleared.
  This is broader than the frozen dependency closure, not a complete Windows SBOM.
- Native DLL, .NET/WebView2 redistribution requirements, SSV code licensing and
  bundled NASA/USGS asset permissions still need review before publication.
- The executable is unsigned. No installer, signing certificate, auto-updater,
  GitHub release, remote account or paid service was created.
- Desktop-only explanatory additions currently have English fallback, not
  completed human-reviewed translations.

The next bounded task is an isolated clean-Windows acceptance run of this exact
ZIP, including native backup dialogs, missing-runtime behavior and private-data
preservation. Do not describe the program as publicly release-ready yet.
