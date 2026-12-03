# Desktop acceptance: October 26, 2026

## Result and scope

The unchanged October 12 unsigned Windows x64 package passed the automated host
acceptance scenarios below. This is **not a clean-Windows guest pass or public
release approval**. No application/renderer/provider code, dependency, operating
system feature or security setting was changed. No remote astronomy refresh,
Windows download, purchase, account creation, commit or publication was performed.

Candidate ZIP SHA-256 remains:
`bccab846720b713bdc8e5005a62d4eecb52159aea7833081bf59bb53a3a8be48`.
The private science cache was preserved; its identifying fingerprint is omitted.

## Verified results

| Check | Observed result |
| --- | --- |
| Full Python suite, including 14 new prerequisite tests | 730 passed in 47.78 s |
| Dependency consistency, October 25 | `pip check`: no broken requirements |
| JavaScript unit tests, October 25 | 76 passed across 15 test files |
| React tests, October 25 | 9 passed |
| TypeScript and production build, October 25 | Passed; existing 700.83 kB main-chunk warning retained |
| Updated desktop smoke script syntax | `node --check` passed |
| Empty-cache native app, first launch and reopen | Passed on host; nine approximate major-body display states |
| Native packaged app with a copied science cache | Earth and Mare Tranquillitatis search, centering, Moon right-drag and clock pause/resume passed |
| Program-directory replacement | Freshly extracted identical ZIP reopened the same private profile successfully |
| Backup migration to a separate profile | Exact records, including IDs, coordinates and timestamps, retained |
| Invalid/unsupported/conflicting/empty file-input imports | Existing records unchanged; conflicts retained local versions |
| Full process restart after migration | Exact records retained; all smoke checks passed again |
| Local service and navigation | Authenticated health/readiness 200; unauthenticated access rejected; refresh 403; foreign navigation rejected |
| Observed page network/errors | No external page/data requests or uncaught page exceptions during the smoke scenarios |
| Cleanup | Test app processes exited 0; ports 8766/9335 closed; test VM stopped |

The empty-cache run uses PowerShell 7.6.5 on the developer PC. It does not prove
Windows PowerShell 5.1 compatibility or absence of host-installed dependencies.
No formatter/linter is configured. The build warning threshold was not raised.

## Test improvements and an actual failure

`backend/tests/test_desktop_prerequisites.py` adds 14 tests using a simulated
registry: absent/old .NET, missing/invalid/old WebView2, user/machine installations
in both registry views, unsupported platform, and rejection before opening a
server or modifying an existing private profile. No host runtime was uninstalled.
These tests validate error paths, not a real machine with WebView2 absent.

`scripts/desktop-smoke.mjs` now compares complete exported records after restart,
tests bad/unsupported/conflicting/empty file-input imports, and explicitly labels
host-only scope and untested native dialogs in its result JSON.

One intermediate migration-reopen run failed the assertion requiring more than
five animation-frame samples. A separate read of that exact test page reported
`document.visibilityState === 'hidden'`. Its successful first-run record and
observed failure are retained; the failure was not converted into a pass.

The harness now enables test-only CDP focused-page emulation, checks visibility
before measuring Moon frames, bounds waits/drags by wall-clock time, rejects
pending commands when the test connection closes, and saves failure JSON. It
does not change normal viewer focus/background behavior. Both fresh migration
and reopen passed with this correction. Their Moon frame intervals were about
5.6 ms median and 5.6-5.7 ms p95 on this host. This is a short, focused test-page
measurement, **not a GPU benchmark or performance guarantee for other machines**.

The import tests drive the real file-input handler through CDP. Empty selection
tests handler behavior, not a user pressing Cancel in the native Windows dialog.

## VirtualBox compatibility probe

The approved VirtualBox 7.2.22 installation started a diskless firmware-only VM
with 512 MB RAM, one virtual CPU, no network, no shared clipboard and no
drag-and-drop. Firmware displayed the expected message that no bootable medium
was present. The VM was then powered off; start, screenshot and stop returned 0.
This establishes basic VM startup on the existing host configuration without
changing Windows features, not Windows-guest or WebView2/GPU compatibility.

No Windows OS was installed in the VM. No host drive was attached. Windows
Enterprise evaluation is an optional, terms-dependent route, **not an SSV
requirement**. Home/Pro testing is more representative of the intended audience
when appropriately licensed media is available.

## Evidence and reproduction

All raw evidence is ignored project-local test material, not release contents:

- `pilot-data/clean-windows/validation-20261025/`: baseline suite/build logs.
- `pilot-data/clean-windows/validation-20261026/`: final 730-test log and hygiene record.
- `pilot-data/clean-windows/host-rehearsal-c/`: empty-cache first/reopen results.
- `pilot-data/clean-windows/vm-boot-probe-20261025/`: configuration, firmware image, startup/shutdown logs.
- `pilot-data/desktop-rehearsals/acceptance-20261026-moon/`: original program and replacement-folder runs.
- `pilot-data/desktop-rehearsals/acceptance-20261026-migration/`: intermediate success and failed hidden-window rerun.
- `pilot-data/desktop-rehearsals/acceptance-20261026-final/`: corrected first/reopen results and screenshots.

From the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
.\backend\.venv\Scripts\python.exe -m pip check
$tests = @(Get-ChildItem scripts -Filter '*.test.mjs' | Where-Object { (Get-Content $_.FullName -Raw).Contains('node:test') } | ForEach-Object FullName)
node --test @tests
node --check scripts/desktop-smoke.mjs
Push-Location frontend
pnpm run test
pnpm run build
Pop-Location
```

For native launch and smoke commands, use the two-window instructions in
[desktop-package-validation.md](desktop-package-validation.md), with a NEW
synthetic profile. The import smoke path now saves the imported backup locally
so its subsequent `--reopen` can compare every field exactly. Do not run these
commands against the owner's normal desktop/browser profile.

## Still unverified

1. SSV on an actual clean Windows guest, including genuinely missing runtimes.
   No suitable Windows installation media is available in the project. A host
   license is not assumed to license an additional guest.
2. Native Windows Open/Save dialog selection and cancellation. CDP handler tests
   are not native-dialog click tests; the required desktop UI tool was unavailable.
3. Windows PowerShell 5.1 runner execution under an approved policy. The existing
   host policy was not weakened to run an unsigned script.
4. Existing release gates: licensing/source redistribution clearance, dependency
   notices, unsigned-build warnings and actual human acceptance.

Owner update, October 26: testing is deferred until the owner's old laptop is
available; its charger is expected October 27. Use that second computer for the
next acceptance run after checking OS/architecture/prerequisites. Do not erase
its existing data or call it a pristine Windows installation without evidence.
No Windows ISO, evaluation registration or VM setup is requested now. The VM
procedure remains an alternative, not a requirement. Do not call the independent
machine/native-dialog gates passed on the strength of host-only evidence.
