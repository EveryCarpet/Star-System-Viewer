# Family candidate: second-computer test

November 19, 2026. This kit contains the unchanged November 18 family application,
an optional offline acceptance runner, and its exact checksum. It does not install
software or prove that the application passed on a clean computer.

## Ordinary family testing

1. Extract the entire Star-System-Viewer.zip into a local folder. Keep _internal
   beside Star-System-Viewer.exe. Do not run from inside the ZIP.
2. Close other SSV desktop windows, then double-click Star-System-Viewer.exe.
   Python, Node and Docker are not required. Supported Windows x64, .NET Framework
   4.6.2+ and an updated WebView2 Runtime are prerequisites. Record prerequisite or
   security messages; do not disable protection or bypass a warning blindly.
3. Search Earth, Vesta, Ceres and Mare Tranquillitatis. Choose a search result to
   move the camera. Check lunar rotation and whether labels are legible on your screen.
4. Pause and resume the clock. The planets move with the clock; the bundled Moon
   and asteroid references are explicitly NOT current ephemerides.
5. Create a lunar pin and Earth bookmark in Saved places. Export a JSON backup
   using the real Windows Save dialog. Cancel a second export and confirm records
   remain. Close SSV fully, reopen it, and confirm the same records/coordinates.
6. Check the native Import/Open dialog, cancellation and importing the exported
   backup. Existing entries should remain without duplicates or loss. Do not delete
   your profile to test migration; use a separate test profile if needed.
7. Optional, while online: enable the CelesTrak satellite sample once, wait for it
   to finish, then search ISS. Inspect the source epoch and OMM/SGP4 badge. Do not
   repeatedly reopen/reset profiles to retry a source error. GP caches last at
   least two hours; a source failure stops requests pending review. The automated
   runner below deliberately does NOT test this online step.

Normal launch uses port 8765 and a persistent private profile independent of the
program folder. The runner uses isolated port 8766; a port conflict must stop the
launch instead of silently changing your saved-place origin. Do not delete data
to work around it. Ordinary browser servers on 8000/8001 can remain open.

The application is unsigned. This is private testing, not public-release approval.
The asteroid references are from August 3, 2026; the Moon uses its documented fixed
reference epoch. Satellites are a bounded sample evaluated when loaded, not live
telemetry or an extension of the planetary clock. Approximate Earth retains the
documented Earth-Moon-barycenter alias. No personal cache is in this ZIP.

## Optional repeatable offline checks

From the extracted TEST KIT directory, use ordinary PowerShell with the existing
execution policy. Choose a NEW absolute local output folder, outside cloud storage.
Close other isolated rehearsals using ports 8766 or 9335 first.

```powershell
.\Run-Acceptance.ps1 -OutputDirectory C:\SSV-Acceptance\family-01
.\Run-Acceptance.ps1 -OutputDirectory C:\SSV-Acceptance\family-01 -Reopen
```

If policy blocks the unsigned script, record that result. Do not change policy
or use an execution-policy bypass. Ordinary manual EXE testing remains separate.
No account, runtime installation, firewall change or source download is requested.

The runner checks the archive hash, extracted file membership/hashes/sizes, 28
offline bodies, Moon/asteroid provenance, Earth/Vesta/lunar search, pause/resume,
real private IndexedDB writes and a synthetic JSON round trip. The second call
checks exact saved records after a complete process restart. It refuses a previous
failed run, a different candidate, an occupied port, and overwriting evidence.

It opens the test process hidden with loopback-only CDP inspection and focus
emulation, captures the actual page, then requests normal closure of only that
process. Normal SSV launch does not enable debugging. It does not exercise native
Open/Save dialogs, certify a clean computer, or measure physical GPU performance.
The online satellite checkbox is checked for availability but left OFF.

Reports first-result.json and reopen-result.json, page screenshots, an isolated
profile and synthetic-backup.json remain under the chosen output directory. No
report is uploaded. Review before sharing: reports include OS/version/model, and
the private profile is NOT a bug-report attachment. Share only selected reports
and screenshots deliberately, not the full profile or personal backup files.

On the development PC only, add -HostRehearsal to both commands and keep the output
under the project pilot-data/clean-windows directory. A host rehearsal is never a
clean-machine pass. Never run it concurrently with the Python suite's port tests.

## Maintainer preparation

Run from the SSV project root. This stages an unchanged, hash-pinned ZIP, not a rebuild:

```powershell
.\backend\.venv\Scripts\python.exe scripts/prepare-clean-windows-test.py --output pilot-data/clean-windows/family-kit-NEW
```

Use a new output each time. Source file acceptance expects exactly this family's
28-body contract. Older October kits remain historical; do not combine their
runner, metadata and application with this kit.

ZIP SHA-256:
`8d6beedb4bcd2ec63647440e97109947795203d56eb02de774c06e2b3d9c52b2`.

## What to report

- Windows version and whether .NET/WebView2 was already installed.
- Exact startup error or warning, if any; do not reset the profile.
- Whether Earth, Moon features, named asteroids and optional ISS can be found.
- Native backup Save/Open/cancel results and whether pins survive restart.
- Screen size/scaling and any unreadable labels or unexpected camera behavior.
- Whether the app closes normally and opens again without a port error.

An automated pass still leaves second-computer/manual acceptance, native dialogs,
asset/dependency release review and unsigned-distribution decisions open.
