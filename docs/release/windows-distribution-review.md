# Windows dependency distribution review

November 19, 2026. This completes a component/notice coverage check for the existing
November 18 Windows candidate, not publication approval or a new application build.
The application, viewer, personal profiles and original package remain unchanged.

Follow-up: [recipient-document packaging](windows-recipient-packaging.md) now
attaches the guide and source/packaging information to a NEW additive candidate.
The second action below is complete for that new delivery, not retroactively for
this unchanged base package. Microsoft distribution conditions remain open.

## What is verified

The candidate contains 28 Python package records. A readable index covers 31
components when CPython, the PyInstaller bootloader and the separately attributed
WebView2 SDK are counted. All 73 preserved notice/provenance files are assigned to
those components and checked byte-for-byte, not replaced with SSV's Apache license.

All 56 native dependency/runtime files have existing upstream byte-match evidence:
28 from the official Python distribution and 28 from pinned dependency wheels.
The generated SSV executable is a separate 57th native entry. These counts apply
to this candidate; older development builds had different native membership.

The three Microsoft runtime candidates match those upstream distributions: two
Python-carried VC runtimes and one NumPy-carried MSVC runtime. The audit now states
this accurately instead of calling their provenance unverified. This does NOT
turn a Python/NumPy archive match into a direct Microsoft redistributable match,
prove the distributor's entitlement, or complete the downstream license terms.

The reviewed executable SHA-256 is:
`65c6bf73e9a24685ffcf4f13c8a270ae3eb4b199a8d6bc42480c3c98d82fc787`.
The policy also pins the package manifest, inventory, notice archive, dependency
versions and every original notice hash. It rejects changed or extra package
files. A different build requires a new review; do not simply refresh hashes to
silence a failure.

## Component-specific findings

- NumPy: retain the complete NumPy, OpenBLAS, LAPACK and GCC license/exception
  texts. The GCC Runtime Library Exception matters; merely finding GPL text does
  not determine the license of SSV. No new claim about compiler eligibility is made.
- PyInstaller: preserve COPYING.txt and its bootloader exception. It allows
  generated executables to use their own license subject to other dependencies.
- pywebview: retain its BSD notice and interop provenance. The five WebView2 SDK
  DLLs have separate verified Microsoft NuGet LICENSE/NOTICE evidence. That SDK
  is not the WebView2 browser Runtime or .NET, which remain external prerequisites.
- proxy_tools: retain the verified BSD-form source notice and conflicting MIT
  package metadata. The review records the discrepancy instead of rewriting it.
- certifi: retain MPL-2.0 and make the exact-version upstream source available to
  recipients via a clear source link. The readable bundled PEM does not justify
  deleting the license notice.
- setuptools: retain all 17 original notice files, not only the top-level MIT
  declaration. Embedded vendored material includes MPL-2.0-covered validation
  code. The component guide links the exact setuptools source release.
- CPython: preserve the full original license, including incorporated-component
  and Windows Distributable Code terms. SSV's Apache license does not replace them.

Authoritative references: [Python licenses](https://docs.python.org/3.14/license.html),
[PyInstaller exception](https://pyinstaller.org/en/stable/license.html),
[GCC runtime licensing](https://gcc.gnu.org/onlinedocs/libstdc++/manual/license.html),
[MPL 2.0](https://www.mozilla.org/en-US/MPL/2.0/),
[WebView2 SDK license](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.3856.49/License),
and [Microsoft redistribution guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files?view=msvc-170).
Version-specific preserved originals take precedence over this summary.

## Exactly what remains for these software notices

1. Establish and document the applicable Microsoft Distributable Code distribution
   basis and downstream terms. The preserved Windows Python notice calls for
   distributors/end users to agree to protective terms and includes Microsoft
   platform, notice and non-endorsement conditions. These concern the Microsoft
   components, not a relicensing of SSV's Apache code. No purchase, end-user
   agreement or claim of legal clearance is made by this review.
2. Attach the readable component/source guide and packaging-change summary to the
   final download. Include the exact-version source pointers for MPL-covered
   components, retain the entire original notice archive and preserve prerequisite
   disclosures. The generated guide is currently review evidence, NOT inserted
   into or claimed to be present in the unchanged existing Windows ZIP.

Scientific-asset provenance, separate-machine acceptance and the owner's approval
of a GitHub destination remain separate release gates. See
[GitHub readiness](github-readiness.md); do not restart all notice work under a
generic "native dependencies unknown" heading.

## Repeatable offline check

From the project root in PowerShell, with the existing backend environment:

```powershell
.\backend\.venv\Scripts\python.exe -m app.windows_distribution_review --package pilot-data/desktop-builds/windows-20261118-family-a/dist/Star-System-Viewer --output pilot-data/release-review/distribution-NEW
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_windows_distribution_review.py backend/tests/test_windows_release_notices.py backend/tests/test_windows_runtime_review.py -q
```

The review writes review.json and DEPENDENCIES.md only to a NEW ignored local
review directory. It executes no packaged binaries, makes no network requests and
installs nothing. Exit 2 with status
`notice_evidence_verified_release_conditions_open` means the evidence check passed
but the two actions above remain open; it is deliberately NOT a release approval.
Validation errors fail before output. Existing output is never overwritten.

The source export includes the small review policy, code and tests, NOT the
Windows package or private review directory. Synthetic tests work without the
local Windows build. Running the real artifact check requires the exact reviewed
candidate locally; a fresh source checkout does not contain it.

Evidence for this session is under
`pilot-data/release-review/windows-distribution-20261119/`.

## Validation recorded

- Working Python 3.12: 1,003 tests passed in 47.48 seconds.
- Isolated release Python 3.14: 1,003 tests passed in 49.09 seconds.
- Final focused notice/runtime/source-export checks: 109 passed, including the
  additional assertion that failed provenance cannot keep a stale verified reason.
- JavaScript: 87 passed; React: 11 passed; translation consistency passed.
- TypeScript and Vite production build passed. The existing 500 kB warning remains
  visible (main chunk 702.14 kB); no threshold or renderer change was made.
- Actual candidate notice review and original frozen-module audit completed;
  both intentionally return exit 2 for unresolved distribution conditions.

The new module uses only the Python standard library and existing project helpers.
No dependency was installed and no kernel, remote scientific data or runtime was
downloaded. This slice did not repeat native desktop interaction tests or certify
another Windows machine. The final source export's own validation receipt stays
beside its ZIP, rather than creating a self-referential archive hash in this file.
