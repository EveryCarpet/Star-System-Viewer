# Windows native dependency verification

Follow-up, November 17: [the isolated release-runtime build](windows-release-runtime.md)
replaces the development Python in a NEW candidate with verified upstream Python
3.14.10. The 28 Python-native files and 28 dependency-native files in that build
are matched to their upstream archives. The October 30 candidate discussed below
is unchanged. Its 33-file wheel receipt set remains valid for that older artifact.

Completed November 17, 2026 (some retrievals are November 18
UTC). This completes the interrupted package-native source/notice comparison.
It does not authorize publication or certify a clean Windows installation.

## Result

All **33 native files carried by 11 installed dependency packages**, and their
**33 already-preserved notice files**, match exact entries in the upstream
wheels identified by retrieved PyPI SHA-256/size records. Archives were not
installed, imported, loaded as DLLs or extracted to the filesystem.

| Package | Version | Native files | Original notice files |
| --- | --- | ---: | ---: |
| cffi | 2.1.1 | 1 | 1 |
| clr_loader | 0.3.1 | 2 | 1 |
| httptools | 0.8.0 | 2 | 3 |
| numpy | 2.5.2 | 15 | 20 |
| pydantic_core | 2.46.5 | 1 | 1 |
| pythonnet | 3.2.1 | 1 | 2 |
| pywebview | 6.2.1 | 7 | 1 |
| PyYAML | 6.0.3 | 1 | 1 |
| sgp4 | 2.27 | 1 | 1 |
| watchfiles | 1.2.0 | 1 | 1 |
| websockets | 17.1 | 1 | 1 |

The existing 80-file notice archive is unchanged. No upstream notice was removed
or rewritten. The remaining 28 native entries are 27 Python-runtime files and
the generated SSV executable; they are not incorrectly marked as wheel matches.
Five WebView2 SDK files already have independent official NuGet evidence.

The reviewed candidate remains:
pilot-data/desktop-builds/windows-20261030-controlled-c/Star-System-Viewer.zip
SHA-256 0be625ac76c8d47d5c6480a1c03248bcdde21094f9e78003211a5a374751d550.
The old October 12 package and owner database were preserved.

## Notices and component distinctions

NumPy's matched, original LICENSE.txt contains the OpenBLAS and LAPACK notices,
plus the GCC runtime license and exception texts. Keep the complete file. The
[GCC runtime exception](https://gcc.gnu.org/onlinedocs/libstdc++/manual/license.html)
has specific conditions; merely seeing GPL in that notice is not a basis for
relicensing SSV or deleting the notice. These receipts do not decide every legal
condition or authenticate the compiler process used by upstream.

Both WebBrowserInterop DLLs match pywebview's 6.2.1 wheel; its BSD notice is already
preserved. At tagged source tree 2fc63cd6a92b8630c14f6d4dd73f9691591f8eea,
[interop/mshtml/README.txt](https://github.com/r0x0r/pywebview/blob/2fc63cd6a92b8630c14f6d4dd73f9691591f8eea/interop/mshtml/README.txt)
identifies the build project. The project/source/assembly metadata were inspected
as text, not built or executed. This establishes upstream context, not a
reproducible-build proof. Do not confuse these two files with the five separately
reviewed Microsoft WebView2 SDK files, the external WebView2 browser Runtime,
Windows system libraries, or .NET prerequisites.

NumPy's hash-suffixed msvcp140 file matches its wheel. That is **not** a direct
Microsoft archive match or an inference about the owner's Visual Studio license.
[Microsoft's distribution guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files?view=msvc-170)
and the preserved Windows Python notice remain relevant to the actual release.
Do not substitute this document for applicable upstream terms.

## Tooling

- backend/app/windows_native_sources.py verifies selected wheel sizes/SHA-256,
  package/version/source identity, bounded ZIP directory/content, exact native
  file bytes and exact preserved notice bytes. No network code is present.
- third_party/native-wheels/provenance.json contains 11 compact, hash-bound
  receipts. Downloaded wheels and raw responses are not source-distribution inputs.
- windows_release_notices.py loads those receipts during the existing artifact
  audit, which is already called by the Windows builder before ZIP creation.
  Changed reviewed versions, membership, native bytes or notices reject the audit.
- Missing receipt-index data fails rather than silently disabling the review.
  The report names files outside this wheel review and explicitly reports the
  runtime-specific TLS input. All release_authorized fields remain false.
- Tests cover altered wheels/notices/versions, duplicate or unsafe ZIP names,
  symlink entries, size limits, source-host checks, integration with the actual
  artifact auditor and the absence of implicit legal approval.

This is build-only tooling. No renderer, scene, astronomical algorithm, provider
selection, camera, source refresh policy or saved-place format changed.

## Reproduce

From the project root, with the existing desktop-build environment:

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_windows_native_sources.py backend/tests/test_windows_release_notices.py -q
Push-Location backend
try {
    .\.venv\Scripts\python.exe -m app.windows_release_notices --build ../pilot-data/desktop-builds/windows-20261030-controlled-c --output ../pilot-data/release-review/my-new-native-audit
} finally {
    Pop-Location
}
~~~

Use a new output directory. Expected exit 2 means the integrity audit completed
with unresolved release review; it is not a successful public-release gate.
The report should show pypi_matched_native_files=33 and an explicit development
Python/TLS issue. The old candidate itself is not rewritten to include this report.
Future builds include the updated audit evidence; they need fresh acceptance tests.

For a newly retrieved pinned wheel, compare against a trusted artifact inventory:

~~~powershell
.\backend\.venv\Scripts\python.exe -m app.windows_native_sources --audit-dir pilot-data/release-review/controlled-windows-20261110/artifact-audit --index pilot-data/release-review/native-components-20261110/numpy-pypi.json --wheel pilot-data/release-review/native-components-20261110/numpy-2.5.2-cp312-cp312-win_amd64.whl --package numpy --version 2.5.2 --output pilot-data/release-review/my-new-numpy-receipt.json
~~~

The parent output directory must exist and the output must not. The helper never
fetches a missing archive or treats an unverified filename as an upstream match.
Original response/archive bytes, hashes and actual retrieval times remain local
in native-components-20261110/ and native-components-20261117/ under
pilot-data/release-review/. Earlier misleading underscore-package metadata was
not used: pinned normalized-name responses were fetched and verified instead.

## Validation

- Packaging/audit baseline: 88 passed.
- Final full Python suite: 887 passed in 41.38 seconds (45 added cases).
- Existing JavaScript tests: 76 passed; React search/simulation tests: 9 passed.
- Translation check, TypeScript and production build passed. The existing
  700.83 kB main chunk / 500 kB advisory is unchanged, not suppressed.
- pip check: no broken requirements. Root/backend/React-build legal documents
  match byte-for-byte after the canonical third-party notice update.
- Read-only final artifact audit: completed with expected exit 2, 33 native
  wheel matches, all 80 original notice files unchanged, and explicit open
  Microsoft/development-runtime issues. This is not release approval.
- Both package ZIP checksums and all 200 old / 163 current manifest files
  were verified unchanged, as was the owner's science database.
- No dependency was installed or upgraded. No new app build, native GUI run,
  clean-machine test, public push or deployment occurred in this slice.

Evidence: pilot-data/release-review/native-components-20261117/ contains
pytest-final.txt, javascript.txt, react-tests.txt, frontend-build.txt,
pip-check.txt, preservation.json and artifact-audit-final/. The existing app
startup/Moon/restart evidence remains in windows-controlled-build.md; those
historical tests were not represented as new checks in this session.

## Concrete remaining runtime decision

The current candidate bundles a customized development Python 3.12.14. Its SSL
constructor requires the 906-byte codex-rejected-cas.pem input previously preserved
without changing trust/reject semantics. This check identifies it; it does not
establish a public redistribution basis for that development runtime. Do not strip
its SSL hook or change certificate verification to make the issue disappear.

[Python's 3.12.14 release page](https://www.python.org/downloads/release/python-31214/)
states that this series is source-only at that version, with 3.12.10 the last
official binary-installer release. Therefore the bundled runtime cannot be
authenticated simply by downloading an official Windows 3.12.14 installer.
Do not downgrade to an old installer merely to obtain a matching version label.

The next build must use an isolated, separately verified upstream Windows Python
distribution with recorded source/hash/notices, leaving backend/.venv and the
working app untouched. Check supported dependency wheels for that Python ABI,
recreate the build environment, regenerate the receipts for changed binaries,
then rerun startup/Moon/restart/backup tests. No Python, system setting or installed
dependency was changed in this session.

## Finite Windows release acceptance

The owner reaffirmed a finished Windows download on November 17. The remaining
release work is limited to:

1. A verified release runtime and dependency/notice bundle, including Microsoft
   components actually redistributed. The wheel comparison above is completed.
2. Exact distributable content and useful first-run behavior, without personal
   science caches or pins. Missing supplemental data must remain honestly absent,
   and unresolved optional data is omitted or explicitly supplied by the user.
3. The final candidate's startup/shutdown, clock, search, Moon when available,
   backup/restore, restart/relocation and failure-path acceptance tests. Complete
   the deferred clean-laptop and native Open/Save dialog test on that candidate.
4. A versioned ZIP/checksum, concise prerequisites/run/backup/known-limitations
   notes, and owner approval of the exact publication destination and contents.

WebView2 and .NET are documented Windows prerequisites; self-contained here means
no separate Python, Node or Docker installation. It does not claim every Windows
component is included. No hosted service, new visualization, tutorial, automatic
updater or paid signing service is added to this acceptance list. Zero future
bugs and zero future dependency/security maintenance cannot be promised.
