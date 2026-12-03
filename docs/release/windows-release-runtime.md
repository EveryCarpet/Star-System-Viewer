# Isolated Windows release-runtime build

November 17, 2026. Retrieval/build evidence also carries November
18 UTC timestamps. **A working unsigned release candidate, not public-release approval.**

Follow-up: the newer [fresh-install reference candidate](desktop-first-run-reference.md)
adds offline lunar exploration without an owner cache. Candidate C and its results
below are preserved; the newer ZIP has its own checksums and acceptance evidence.

## Outcome and exact artifact

The self-contained application now runs on a separately obtained official Windows
Python runtime rather than the customized development runtime. No system installer
ran, and the working backend/.venv, system PATH, registry, file associations and
personal profiles were not changed. No renderer or astronomy algorithm changed.

~~~text
pilot-data/desktop-builds/windows-20261117-release-c/
  Star-System-Viewer.zip
  dist/Star-System-Viewer/Star-System-Viewer.exe
~~~

- ZIP size: 35,557,872 bytes.
- ZIP SHA-256: `0546554172b75ff3ce31b0c8dde5c2be5233911be715ab165a42f70d41352485`.
- EXE SHA-256: `ca07f8a561878bda210bd174848b6003e1a9ad7efd1b235a298f13f64b081801`.
- Package manifest: 154 files / 80,350,268 bytes, excluding the manifest itself.
- Python 3.14.10 x64; OpenSSL 3.5.9. The real SSL context requires certificate
  verification and hostname checks. The development-specific TLS file is absent.
- No Python, Node or Docker installation is needed to run the extracted folder.
  Windows, .NET and an updated Edge WebView2 Runtime remain prerequisites.

Keep the entire extracted folder together. Existing package/profile/backup
instructions in ../desktop-package.md still apply. The artifact's READ-ME.md is
the guide captured at build time; later source-document edits do not rewrite it.

## Upstream runtime and security

Python's documented [NuGet build package](https://docs.python.org/3.14/using/windows.html#the-nuget-org-packages)
was obtained from:
https://api.nuget.org/v3-flatcontainer/python/3.14.10/python.3.14.10.nupkg

The package is 15,589,216 bytes, SHA-256
`f54ba67c9951c3d773ea47d2bb095150c037c399f0423a968bcda22809241784`.
Its size and SHA-512 matched NuGet's separately retrieved catalog record before
extraction or execution. The nuspec identifies the Python Software Foundation
and CPython commit b703b2c. This is archive evidence, not a reproducible-build or
publisher-signature claim.

third_party/python/3.14.10/provenance.json records all 1,378 tools/ file hashes;
its original LICENSE.txt is retained unchanged, including Windows distribution
conditions. Runtime binaries are NOT vendored into source directories. Extraction
goes only to a NEW directory under pilot-data/release-env and rejects changed
archives, escaping/duplicate/linked entries and overwritten output directories.

[Python 3.14.10](https://www.python.org/downloads/release/python-31410/) includes
the upstream compromised-CA protection. It is preserved intact. The separate
release environment also uses certifi 2026.10.19. No SSL hook was stripped, no
certificate verification was disabled, and the old development runtime was not
edited. Existing working/server dependency pins remain unchanged.

## Build and audit changes

- windows_release_runtime.py prepares and verifies the pinned upstream runtime.
- desktop_packaging.py accepts explicit runtime provenance and pinned wheel
  evidence, recording the project-relative build environment rather than assuming
  backend/.venv. No private absolute host paths are needed in that record.
- windows_release_notices.py reads the recorded site-packages location, identifies
  local runtime files before first-party files, and verifies used runtime sources
  against the upstream manifest. Frozen standard-library code is compared using
  the matching Python interpreter. Runtime and dependency module counts are separate.
- windows_native_sources.py can regenerate exact bundle receipts from recorded
  local PyPI metadata and wheel hashes. A new ABI does not inherit the old cp312
  receipt set or require weakening exact binary/notice membership checks.
- The native-source policy distinguishes archive-verified runtime files from
  historical runtime paths that were merely recorded. Unreviewed sources still
  block ZIP creation. No DLLs are deleted or patched after collection.

The new inventory contains 1,071 Python modules: 708 verified dependency modules
and 313 verified runtime modules, with first-party/namespace entries separate.
All 56 non-application native files have upstream byte evidence: 28 runtime files
from the official Python archive and 28 dependency files from seven pinned wheels.
The remaining native entry is SSV's generated executable. The 73 preserved notice
files are selected from this clean environment; the old 80-file archive remains
unchanged. Unneeded httptools/YAML/watchfiles/websockets extras from the larger
working environment are not part of this desktop's asyncio/h11/no-websocket path.

The source-only legacy proxy_tools 0.1.0 dependency required a local wheel build.
Its sdist SHA-256 and sole module match the existing pinned upstream source review.
Its small setup.py/setup.cfg were inspected before execution; the build used the
existing setuptools without fetching build dependencies. Original BSD notice
and the upstream MIT-metadata discrepancy remain explicitly preserved. No source
or package version was changed.

backend/requirements-windows-release.txt records the release pins separately.
requirements-windows-release.lock.txt pins all 37 wheelhouse packages, including
test/build transitive dependencies, by version and SHA-256. Its proxy_tools line
accepts the reviewed sdist or the exact locally built wheel. All wheels were
downloaded before installation; the new virtual environment was installed offline.
The verified upstream runtime also supplies the initial pip 26.2.2. This lock does
not promise identical rebuilt wheel/ZIP bytes on every future machine.

## Validation actually completed

| Check | Result |
| --- | --- |
| Full suite in official Python 3.14 release environment | 911 passed in 42.38 seconds |
| Full suite in unchanged working environment | 911 passed in 39.41 seconds |
| JavaScript tests | 76 passed |
| React search/simulation tests | 9 passed |
| Translation check, TypeScript and production build | Passed |
| Existing frontend chunk warning | 700.83 kB / 500 kB threshold unchanged |
| Release dependencies and hash lock | pip check passed; offline hash-checked dry run passed |
| Fresh frozen-app profile without cache | Nine offline approximate body states, Earth search, clock and private-backup checks passed |
| Copied-cache Moon profile | Mare Tranquillitatis search and right-drag rendering passed |
| Full restart | Bookmark and lunar pin retained exactly: latitude 8.5 degrees, longitude 31.4 degrees east |
| ZIP extracted into a different program folder | Same profile/origin reopened; Moon and saved records passed |
| Normal closure | Every completed launcher run exited 0; loopback test listeners closed |
| Authentication/read-only behavior | Authorized health/ready 200; unauthorized health 401; sync 403 |
| Backup input validation | Malformed/unsupported/conflicting/empty imports preserve records |
| Observed page errors / external page-data requests during smoke tests | None |

The real frozen WebView2 screenshots for Earth and Moon were inspected. Moon
frame-callback intervals: first run 141 samples, median/p95 5.6/5.6 ms; reopen
138 samples, 5.6/5.7 ms; relocated reopen 140 samples, 5.6/5.7 ms. These are
focus-emulated callback intervals, not GPU FPS or a promise for other hardware.
DOM/file-input handlers were tested, not native Windows Open/Save dialogs.

Candidate A froze but the source audit correctly blocked ZIP creation over an
uppercase VCRUNTIME140.dll record versus lowercase archive spelling. Windows
case-insensitive lookup was fixed while rejecting case-colliding manifest entries.
Candidate B passed startup but its audit combined runtime/dependency module counts;
the counter was corrected and candidate C rebuilt and fully checked. Earlier
attempts and logs are retained, not presented as the final candidate.

## Repeat the local build

Developer workflow, from the project root, using the recorded archives/wheelhouse.
Use NEW runtime, environment, build and evidence directories. Preparation refuses
overwrite. Re-download missing inputs only from their recorded pinned sources,
verify hashes and regenerate the explicit wheel input index; do not invent missing
evidence or relax checks. This is not a request for end users to install Python.

~~~powershell
.\backend\.venv\Scripts\python.exe -m app.windows_release_runtime --archive pilot-data/release-review/release-runtime-20261117/python.3.14.10.nupkg --output pilot-data/release-env/my-new-python
.\pilot-data\release-env\my-new-python\tools\python.exe -I -m venv pilot-data/release-env/my-new-venv
.\pilot-data\release-env\my-new-venv\Scripts\python.exe -I -m pip install --no-index --find-links pilot-data/release-review/release-runtime-20261117/wheels --require-hashes -r backend/requirements-windows-release.lock.txt
.\pilot-data\release-env\my-new-venv\Scripts\python.exe scripts/build-desktop.py --output pilot-data/desktop-builds/my-new-candidate --runtime-provenance third_party/python/3.14.10/provenance.json --wheel-evidence pilot-data/release-review/release-runtime-20261117/wheel-inputs.json
~~~

For the new candidate's offline audit, use the MATCHING release interpreter:

~~~powershell
Push-Location backend
try {
    ..\pilot-data\release-env\venv-314\Scripts\python.exe -m app.windows_release_notices --build ../pilot-data/desktop-builds/windows-20261117-release-c --output ../pilot-data/release-review/my-new-release-runtime-audit
} finally {
    Pop-Location
}
~~~

Expected exit 2 still reports open distribution review, not an integrity failure
or automatic legal clearance. Metadata retains the distinction between an archive
match via Python/NumPy and a direct Microsoft redistribution authorization.

The existing packaged-desktop-rehearsal.ps1 and desktop-smoke.mjs commands apply
with candidate C as Package and a fresh project-local test profile. No owner
default profile is used. Historical package/profile instructions remain in
windows-controlled-build.md. Evidence is under
pilot-data/release-review/release-runtime-20261117/; synthetic test profiles are
under pilot-data/desktop-rehearsals/release-20261117-*/. None are release inputs.

## Remaining release gates

The development-runtime provenance blocker is closed for this new candidate.
The following are NOT yet complete:

The initial nine-body-only content limitation of candidate C is addressed for
basic Moon surface exploration in the newer fixed-reference candidate. That is
not a current lunar ephemeris or permission to bundle private/supplemental caches.
Remaining release gates for that newer candidate are:

1. Final distribution obligations and exact content review, including remaining
   Microsoft component terms and scientific/asset scope. Existing notices and
   sources are preserved, not relabeled Apache or treated as blanket permission.
2. Deferred clean-laptop/native Open/Save dialog acceptance on the final content
   candidate. Same-machine tests with Python removed from PATH are not this test.
3. Final versioned download/checksum/instructions and owner publication approval.

The existing approximate provider, Earth-Moon-barycenter compatibility alias,
cached supplemental epochs, private storage and request guards are unchanged.
No new kernel, hosted service, major visualization or paid account was introduced.
No push, deployment, code-signing purchase or system runtime installation occurred.
