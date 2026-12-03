# Recipient-document packaging

November 19, 2026. The software-notice handoff is now an implemented packaging
step, not a task for the owner to assemble manually. It creates a new candidate
ZIP from the already reviewed November 18 application without rebuilding it.
The original Windows ZIP, executable, profiles and source snapshots are preserved.

## Responsibility split

- Development work: generate the readable dependency/source index, preserve original
  notices, include the Python packaging summary, create/check ZIPs and maintain tests.
  The new app.windows_recipient_package command handles these tasks offline.
- Owner decisions: approve the actual public destination/contents and the applicable
  distribution terms. Code cannot truthfully record an agreement the owner has not
  made or establish a license entitlement from a DLL checksum.
- Other-hardware acceptance: use the separate laptop when available. A test on this
  development computer is not evidence of success on an independent machine.

There is no required purchase, trial account, or demand to learn Python/Git to
finish this document handoff. No one needs to manually sort 73 notices. The tool
does not install Visual Studio, the VC Redistributable, .NET or WebView2.

## What is delivered

The new Star-System-Viewer folder contains every original application file plus:

- START-HERE.html: readable offline instructions, dependency index, exact-version
  source links and local links to license documents. No scripts, analytics, fonts
  or other remote resources are loaded. Upstream links contact sites only on click.
- recipient-documents/DEPENDENCIES.md: the complete component review, with the
  recipient-document handoff marked completed and Microsoft terms still open.
- recipient-documents/PYTHON-LICENSE.txt: an unmodified convenience copy extracted
  from the existing, hash-verified notice archive, including its Windows conditions.
- recipient-documents/PACKAGING-CHANGES.md: the Python packaging summary, source
  availability, prerequisite/privacy notes and precise remaining license question.
- recipient-documents/review.json: machine-readable evidence for these documents.

The original package-manifest.json remains unchanged and covers the base files.
The external delivery-manifest.json covers EVERY file in the new delivery ZIP,
including the five additions, with sizes/hashes and the unchanged executable hash.
The original SSV license index may describe earlier review stages; the added
recipient review records this follow-up without rewriting historical evidence.

Each copy is checked against the original verified manifest. ZIP membership and
decompressed bytes are checked independently after creation. Fixed timestamps and
ordering make this document-only ZIP reproducible in the same Python/compression
environment. Cross-version compressor output is not guaranteed. Unknown extras, private files,
links, altered inputs, unsafe source links and existing output paths are rejected.
An interrupted operation leaves INCOMPLETE.txt and no success receipt; do not use
that directory. No cleanup deletes previous builds or user data.

## Run from the project root

```powershell
.\backend\.venv\Scripts\python.exe -m app.windows_recipient_package --package pilot-data/desktop-builds/windows-20261118-family-a/dist/Star-System-Viewer --output pilot-data/desktop-delivery/recipient-NEW
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_windows_recipient_package.py backend/tests/test_windows_distribution_review.py -q
```

Exit 2 with status `recipient_documents_attached_release_conditions_open` means
the new package and its receipt were successfully verified but publication terms
remain open. This is not an integrity failure, automatic approval or a public
upload. The package command executes no application, fetches no data, accepts no
agreement, and does not produce a new code-signed executable. All previous
separate-machine/native-dialog and scientific-asset limitations still apply.

## What the license research established, and did not

The preserved Python Windows notice specifically discusses redistribution of its
Windows binary build and scopes its extra restrictions to Microsoft Distributable
Code. The [upstream notice](https://github.com/python/cpython/blob/main/PC/crtlicense.txt)
is therefore more relevant than assuming that all SSV code becomes restricted.
It also calls for protective downstream terms. The general
[Microsoft guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files?view=msvc-170)
requires applicable redistribution rights; it does not demonstrate the owner's
rights or identify the whole set of terms applying to separately supplied NumPy
runtime code. We have not established that a paid Visual Studio license is needed.

This session finishes the technical recipient-document action. It does not invent
an end-user agreement, accept indemnities, buy a license, or mark the remaining
distribution-basis/assent question resolved. Owner approval of a new legal text
would require showing that actual text and scope first, not a vague "proceed."
SSV's first-party Apache-2.0 choice remains unchanged.

Evidence belongs in pilot-data/release-review/windows-recipient-20261119/ and the
new candidate/receipt under pilot-data/desktop-delivery/, never in source control.

## Verified candidate and checks

The final local output is pilot-data/desktop-delivery/recipient-20261120-final/.
The November 19 candidates are preserved. A November 20 path-safety follow-up
rejects dangling Windows junctions before any source access; it does not change
the generated package bytes. Its evidence is in
pilot-data/release-review/windows-recipient-20261120/.
Star-System-Viewer-Windows-candidate.zip contains 158 unchanged original files
plus five documents. It is 35,066,473 bytes, with SHA-256
`98997233cbeaa794a93f5eab8e0577545d1f684e47811661bb047b8c9e0878e3`.
The executable still has SHA-256
`65c6bf73e9a24685ffcf4f13c8a270ae3eb4b199a8d6bc42480c3c98d82fc787`.
A second independent packaging run produced an identical ZIP. The older Windows
ZIP, original executable, private science database and earlier source ZIP were
also checked and are unchanged.

- Final working Python 3.12: 1,019 tests passed in 46.73 seconds.
- Final release Python 3.14: 1,019 tests passed in 46.18 seconds.
- Final focused recipient/review tests: 32 passed, including 16 new recipient cases.
- JavaScript: 87 passed. React: 11 passed. Translation and TypeScript checks passed.
- Vite production build passed; the 500 kB warning remains at 702.14 kB.
- START-HERE.html: all seven local links resolve; 31 explicit upstream links;
  no scripts, images, iframes, forms or automatic remote resources.
- Both package trees and ZIP members were verified against sizes/hashes.

No new dependency, kernel, installer, account, runtime patch or viewer UI change was
introduced. No app was launched in this documentation-only step; previous desktop
results are not being relabeled as a new native-dialog or separate-laptop test.
No new user agreement was drafted or accepted. No Git commit or upload occurred.
