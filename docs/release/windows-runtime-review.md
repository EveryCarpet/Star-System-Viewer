# Windows VC/UCRT evidence review

Follow-up, November 10: [the controlled build](windows-controlled-build.md) removes
the unrelated 44-file group through controlled collection, not post-build deletion.
Startup, Moon and restart checks passed. The three remaining VC runtime candidates
still require review. The October 28 findings below describe the preserved old ZIP.

Review completed 2026-10-28. This is a packaging/provenance finding, not a legal
opinion or a statement that a particular owner holds a Microsoft license.
No software was installed, updated, purchased or published. The tested
Windows package was not modified or executed.

## Finding

The existing windows-20261012-d artifact contains 47 VC/UCRT candidates,
3,177,712 bytes in total. All declare x64 machine type in their PE headers.

| Files | Count | Declared file version | Build-record source |
| --- | ---: | --- | --- |
| VCRUNTIME140.dll and VCRUNTIME140_1.dll | 2 | 14.44.35211.0 | Python runtime directory |
| NumPy's hash-suffixed msvcp140 DLL | 1 | 14.40.33810.0 | Installed numpy.libs; bytes matched |
| api-ms-win-core-* | 29 | 10.0.26100.4654 | External libheif/libheif/bin tools directory |
| api-ms-win-crt-* | 14 | 10.0.26100.4654 | Same external tools directory |
| ucrtbase.dll | 1 | 10.0.26100.4654 | Same external tools directory |

The 44-file tools-directory group is the important new finding. Those paths
were read as strings in the existing PyInstaller COLLECT record, not opened.
Their exact SDK/redistributable origin and applicable redistribution evidence
are unverified. Do not infer that libheif's license covers them.

This points to build-environment DLL discovery contamination. The exact search
mechanism has not yet been reproduced; it is not proof of malicious code or
of an application crash. Likewise, a version difference between NumPy's STL
and Python's VC runtime does not by itself prove an ABI problem.

## Microsoft guidance and what it establishes

Microsoft's [VC redistribution guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files?view=msvc-170)
ties redistribution to the relevant Visual Studio license and software terms.
The [Visual Studio 2022 list](https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution)
identifies redistributable locations and excludes debug_nonredist. These pages
are guidance, not a match between a specific bundled DLL and an official
archive, and not evidence of the owner's entitlement. An ordinary directory
named redist cannot establish either fact.

Microsoft's [UCRT deployment guidance](https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment?view=msvc-170)
identifies UCRT as an OS component on Windows 10 and later. It describes
SDK-provided files for local deployment, while preferring system deployment.
On Windows 10/11 the system UCRT is used even if an app carries a local copy.
That supports investigating omission of this redundant group in a future
Windows 10/11-only build. It is not permission to remove arbitrary DLLs from
a tested artifact or to claim older Windows support.

Only these three public documentation pages were retrieved this session.
Original response bytes, URLs, actual UTC retrieval times and SHA-256 values
are retained in ignored official-guidance evidence. No binaries were downloaded.
Do not convert these documentation snapshots into a fabricated Microsoft license.

## Original notice preserved

The previous package already contains runtime/python/LICENSE.txt in its
build-environment notice archive. The artifact-bound archive preserves that
file unchanged, including its additional Windows-binary-build conditions
concerning Microsoft Distributable Code. The audit does not substitute a
generic Apache/MIT notice or infer that Python's license covers NumPy's
vendored DLL or the 44 unrelated copies.

Exact upstream archive matching and the applicable terms for the two VC
runtime files and NumPy's C++ runtime remain open. Hashes and PE metadata
identify inspected bytes; they do not resolve those questions.

## Tooling implemented

backend/app/windows_runtime_review.py is build tooling only. It:

- Recognizes scoped VC runtime/STL, UCRT and core/CRT API-set candidates,
  including the hash-suffixed NumPy filename.
- Reads the bundled PE fixed-version resource and machine type without loading
  or executing the DLL. Uses the existing pinned pefile build dependency.
- Keeps exact paths within the bundle, byte counts and SHA-256 hashes.
- Classifies recorded source strings without reading external directories or
  emitting usernames and full host paths.
- Refuses malformed/missing version resources and excessive input sizes rather
  than reporting invented versions.
- Leaves every candidate needs_review and official_archive_match_verified false.
  A redist-shaped path or installed-source match never clears redistribution.
- Makes no network, Authenticode or revocation calls.

windows_release_notices.py includes this ledger as microsoft_runtime_review
in inventory.json and adds an explicit Microsoft-runtime issue. It is also
used by the already-wired future Windows builder. Original notice text is
unchanged: the archive still contains 80 files. No new dependency or runtime
app import was added. This is not a general Microsoft-DLL scanner or an
automatic legal-clearance engine.

## Reproduce

From the project root, using the recorded desktop-build environment:

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_windows_runtime_review.py backend/tests/test_windows_release_notices.py -q
Push-Location backend
try {
    .\.venv\Scripts\python.exe -m app.windows_release_notices --build ../pilot-data/desktop-builds/windows-20261012-d --output ../pilot-data/release-review/my-new-runtime-audit
} finally {
    Pop-Location
}
~~~

Use a new output directory. Existing evidence is never overwritten.
Exit 2 with a written report means the integrity audit completed but review
remains open. Exit 1/exception is a failed audit, not completed evidence.

Current ignored evidence:
pilot-data/release-review/windows-runtime-20261028/

- before/ and pre-edit-status.txt: scoped pre-edit snapshots.
- official-guidance.json and official-guidance/: original retrieved guidance.
- artifact-audit/inventory.json: all 47 per-file runtime records alongside
  the original 1,114 embedded-module / 197 collected-file audit.
- artifact-audit/notice-texts.zip: original 80 notice/evidence files.
- baseline-tests.txt, pytest.txt, javascript.txt, react-tests.txt,
  frontend-build.txt, verification.json: validation and preservation evidence.

## Validation

On 2026-10-28:

- Pre-edit packaging/licensing baseline: 86 passed.
- Focused runtime/audit tests: 58 passed.
- Full Python suite: 809 passed in 37.25 seconds (32 added cases).
- Existing Node unit tests: 76 passed.
- React search/simulation tests: 9 passed.
- Production TypeScript/React build: passed. Existing 700.83 kB main chunk
  and its 500 kB warning remain unchanged; nothing was hidden or split.
- pip check and scoped Git whitespace check: passed.
- Read-only artifact audit: completed with expected exit 2, 47 runtime
  candidates, 80 notices, 792 verified third-party modules and open review.
- All 200 original manifest-listed package files, the old executable/ZIP,
  and the owner science-cache checksum were verified unchanged.
- Root/backend/React-build legal documents remain byte-identical.
- Original notice ZIP is byte-identical to the preceding completed audit:
  SHA-256 a86dc79b05eba8410432f4edae61bcedda4d46757731b9111b74f6e6292ec332.

The parser was exercised on the real 47 bundled candidates as well as focused
fixtures for naming, source classification, resource parsing, malformed input,
privacy and audit integration. No new Windows freeze, startup, native-dialog,
clean-laptop, Docker or interactive browser test was performed in this slice.
No application/renderer/astronomy code changed, and no dependencies were added.

## Follow-up task (completed November 10)

The task was to make a NEW Windows 10/11-only build with a controlled native-library search
environment, prevent the unrelated tools-directory copies from entering it,
and verify actual collected DLLs plus startup on the resulting candidate.
Keep the old ZIP/executable intact. Investigate discovery before deciding
which OS-provided files can be omitted; do not blindly filter every API-set
name or discard VC runtimes needed by Python/NumPy.

That clean candidate will still require exact native-source/terms review,
the remaining Python-native/OpenBLAS/WebBrowserInterop work, and the deferred
laptop/native-dialog checks before a Windows binary release. Source-only alpha
review is a separate path and need not wait for all binary packaging gates.
Owner approval is still required before any publication.
