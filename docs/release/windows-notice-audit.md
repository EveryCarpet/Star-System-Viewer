# Windows dependency and notice audit

Completed this bounded pass on 2026-10-28 after the prior session was interrupted.
**No owner action is needed to use the results of this audit.**
No new Windows application was built, installed, executed or published in this
pass. The existing tested executable and ZIP remain unchanged.

Follow-up: the [VC/UCRT evidence review](windows-runtime-review.md) now records
47 candidates and identifies 44 copies collected from an unrelated tools
directory. The historical results below remain intact; the follow-up has its
own report and validation evidence.

## What now works

The build tooling can inspect a trusted local PyInstaller artifact instead of
assuming everything installed on the development machine is shipped.
It reads the executable's embedded module table without running the application,
compares it to the build records, checks selected dependency source/code and
file identities, and preserves the relevant original notices.

Future Windows builds write two distinct evidence folders:

- build-environment-notices: the conservative installed-environment inventory.
- bundled-software-notices: artifact-bound module/file evidence, the selected
  original notices, and the verified supplemental notices described below.

The second folder contains inventory.json and notice-texts.zip. They do not
supersede the root SSV license documents or certify redistribution rights.
Integrity failures abort packaging. Unresolved native licensing remains
needs_review with release_authorized false, not a claim of clearance.

## Verified against the existing artifact

| Evidence | Result |
| --- | --- |
| Embedded PYZ entries matched to build records | 1,114, including 5 namespaces |
| Third-party Python modules compared with compiled installed source | 792 matched |
| Selected Python distributions | 33 |
| PyInstaller COLLECT file entries | 197 inspected and hashed |
| Native files, including the executable | 105; exact membership checked |
| Preserved notice/evidence files | 80 |
| Existing package-manifest files checked for unchanged content | 200 |
| WebView2 SDK DLLs matched to the official archive | 5 |
| Original Windows ZIP and owner science-cache checksums | Unchanged |

The code comparison normalizes source filenames because PyInstaller strips
paths. It does not execute the compiled code. Namespace entries have no source
code and are counted separately, not invented as missing external files.
Different package counts are intentional: the build environment also contains
tools and packages that are not normal application imports. PyInstaller's
bootloader/bootstrap notice is retained separately.

This is not a proof that all 1,114 entries have independently authenticated
source. SSV modules, the standard library and bootstrap require their separate
version context. Recorded Python-runtime and Windows system paths outside this
project are not read. Native hashes identify bytes; they do not establish that
the containing Python package licenses every native subcomponent.

## Notices recovered

### proxy_tools 0.1.0

The installed distribution and published source archive omit the license file.
Package metadata says MIT, while the source header and upstream notice say BSD.
The published 0.1.0 source, installed source and source at upstream commit
db43f1e35d4f90a65c5a4d56d9e9af88212ec6e6 are byte-identical.

The original notice and provenance are retained in
third_party/proxy_tools/0.1.0/. Original wording, including its unusual final
sentence, is preserved rather than replaced by a generic license template.
The supplement is tied to the reviewed version and source hash. A change
requires another review. The missing text is resolved; the upstream metadata
inconsistency remains recorded, not silently corrected in site-packages.

Sources: [pinned upstream notice](https://github.com/jtushman/proxy_tools/blob/db43f1e35d4f90a65c5a4d56d9e9af88212ec6e6/LICENSE.txt),
[published version](https://pypi.org/project/proxy_tools/0.1.0/).

### Microsoft.Web.WebView2 SDK 1.0.3856.49

The bundled Core and WinForms DLLs and the ARM64/x64/x86 loader DLLs were each
matched byte-for-byte to entries in Microsoft's versioned NuGet archive.
The original LICENSE.txt, NOTICE.txt and per-file provenance are retained in
third_party/microsoft-webview2/1.0.3856.49/. The complete additional upstream
attributions are preserved, not translated or summarized away.

The audit rejects a changed, missing or additional SDK DLL and altered notices.
This evidence covers these SDK files, not the separate WebView2 browser Runtime,
.NET prerequisite, Windows runtime DLLs or pywebview WebBrowserInterop files.
Nothing was installed and no Microsoft account or paid product was needed.

Sources: [official version and license](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.3856.49/License),
[Microsoft's distinction between SDK files and Runtime deployment](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution).

The small proxy source archive and the 9,025,251-byte NuGet archive were retrieved
only for the earlier audit and remain in ignored local evidence. No dependency
was installed/upgraded. Only notice text and provenance, not SDK binaries or
source archives, were added under third_party/. Retrieval timestamps are kept
as recorded; the completion date above does not replace them.

## Verification

On 2026-10-28:

- Complete Python suite: **777 passed in 39.79 seconds**.
- Node unit tests using node:test: **76 passed**.
- React simulation/search tests: **9 passed**.
- Python dependency consistency: pip check passed.
- React production build, including TypeScript: passed.
- Canonical root, backend and React-build legal documents: byte-identical.
- Final notice ZIP: original recorded hashes and supplemental bytes verified.
- The original Windows ZIP, all 200 recorded package files and the owner cache
  were verified unchanged.

The existing React main chunk remains 700.83 kB, 192.27 kB gzip. The 500 kB
warning remains visible. No rendering or astronomy changes were made.
No new Docker image or Windows executable was built; no native-dialog or
clean-laptop test was performed. Future-build integration is wired and the
auditor was tested on the real earlier artifact, not on a newly frozen app.

Final ignored evidence lives in
pilot-data/release-review/windows-notices-20261028/:
pytest.txt, javascript.txt, react-tests.txt, frontend-build.txt,
verification.json, and artifact-audit/{inventory.json,notice-texts.zip}.
The notice ZIP SHA-256 is
a86dc79b05eba8410432f4edae61bcedda4d46757731b9111b74f6e6292ec332.
Earlier intermediate reports in windows-notices-20261026/ are preserved.

## Repeat the read-only audit

Use the recorded Windows/Python build environment and the corresponding build
work files. A moved checkout, changed dependency environment or changed SDK
requires a new build/review; do not weaken checks to make old evidence pass.
Run from the SSV project root in PowerShell, with a NEW output folder:

~~~powershell
New-Item -ItemType Directory -Path .\pilot-data\release-review -Force | Out-Null
Push-Location backend
try {
    .\.venv\Scripts\python.exe -m app.windows_release_notices --build ../pilot-data/desktop-builds/windows-20261012-d --output ../pilot-data/release-review/my-windows-notice-audit
} finally {
    Pop-Location
}
~~~

The audit reads only the local project and performs no network calls.
It never modifies the target executable or earlier evidence.
Use this only for trusted local builds, not arbitrary downloaded executables.
Exit 2 with a written needs_review report is the current expected outcome:
the integrity checks completed, but native redistribution review remains open.
An exception/exit 1 means the audit failed and its result must not be treated
as completed evidence. Existing output directories are refused.

Focused and full checks, also from the project root:

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_windows_release_notices.py backend/tests/test_desktop_packaging.py backend/tests/test_release_notices.py backend/tests/test_release_licensing.py -q
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
pnpm --dir frontend run test
pnpm --dir frontend run build
~~~

## Remaining work

1. Complete component-specific notice/redistribution review for the identified
   VC/UCRT DLLs, Python-native components, NumPy/OpenBLAS and WebBrowserInterop.
   Reuse the file hashes and original notices; do not classify every DLL as MIT
   or Apache because its containing package is.
2. Independently finish the React dependency-notice inventory and scientific-data
   release scope. This Windows audit does not cover those.
3. Review an SSV-only source export for private data/secrets and any proposed
   history. Do not publish the parent repository.
4. Only then build/revalidate a new license-bearing release candidate, complete
   the deferred laptop/native-dialog checks and obtain owner publication approval.

No email/account setup, payment or laptop action is required to complete this
audit. The laptop test remains deferred. The VC/UCRT ledger has since been
implemented; see the follow-up above for the provenance gap and next bounded
clean-build task. Native redistribution closure is still not claimed.
