# Windows release candidate - November 25, 2026

This is a tested local candidate, not publication approval. It replaces neither
older downloads nor personal profiles. No account, purchase, commit or upload was
performed. First-party source remains Apache-2.0; upstream components/data retain
their terms. The source export excludes parent Git history and sibling files.

## The three remaining packages

1. **Legacy stellar disclosures: implemented and tested.** Six preserved fixed
   illustrations now expose unknown measurement/retrieval epochs and distinguish
   a system marker from a physical star and planet offsets from real ephemerides.
   Old cache reads receive the same warnings without a database migration. Their
   numbers, IDs, radii, sort order and colors match the previous source candidate.
   See [the exact scientific limitations](legacy-stellar-disclosures.md).
2. **Windows/source delivery: built and technically checked.** The executable
   includes the corrected official UTF-8 lunar asset and the disclosures. The
   recipient ZIP includes an offline START-HERE.html checklist, versioned source
   pointers and all original notices. Publication conditions are NOT resolved by
   a successful build: Microsoft-runtime distribution conditions require
   separate review before distributing the Windows binary.
3. **Separate-laptop acceptance and publication: prepared, not passed.** The
   separate-machine check is independent of source publication. Native Save/Open dialogs, real
   hardware behavior, destination/security-reporting setup and owner publication
   approval remain pending. No new visualization feature is part of this gate.

## Exact Windows download

From the project root:

`pilot-data/desktop-delivery/recipient-20261125-release/Star-System-Viewer-Windows-candidate.zip`

- Size: 35,066,269 bytes.
- SHA-256: `3e307e14dd71fc107d63edc70a6408dd6f08f7c3da9e168335d230ffa9edd899`.
- EXE SHA-256: `24b787c40720f3ca20b4e67a1790b95652cbf16683c7c4f1f36737c1543d9891`.
- 158 unchanged base-package files plus five recipient documents; 163 total.
- CPython 3.14.10 and 28 frozen Python dependencies; all 56 native dependency
  files and 73 original notices match the reviewed November 18 predecessor.
- The base_library ZIP container hash changed, but all 155 decompressed members
  are identical. No native dependency was replaced or manually removed.

Extract the entire folder, read START-HERE.html and launch Star-System-Viewer.exe.
Keep _internal and the other files together. Python, Node and Docker need not be
installed. Windows 10/11 x64, .NET Framework 4.6.2+ and Edge WebView2 Runtime remain
prerequisites. The app is unsigned; record security blocks rather than bypassing
them. Default profiles remain separate from the program folder. Back up Saved
places before an upgrade; never delete the profile or change its stable port to
work around a second running instance.

The separate history-free source archive and its exact SHA-256 are recorded in
`pilot-data/github-source/github-20261125-release-candidate/source-review.json`.
Its external validation.json records checks against that exact snapshot; it is
not a Windows installer or permission to upload the parent repository.

## Technical validation

- Full working Python 3.12 suite: 1,065 passed in 45.98 seconds.
- Full isolated release Python 3.14 suite: 1,065 passed in 45.77 seconds.
- JavaScript: 100 passed. React clock/search: 11 passed.
- Translation-source check, TypeScript and Vite production build: passed.
- Existing 500 kB warning retained: main chunk 702.14 kB, gzip 192.67 kB.
- A relative-path failure in document packaging was found during the real run,
  fixed and regression-tested (17 recipient tests); it did not affect the EXE.
- Runtime graph: 37 assets, no raw inputs, personal databases or extra files.
- Scientific audit: 11 pinned files/four packaged physical assets; 9,085 official
  lunar records match the local UTF-8 source, with zero remaining encoding errors.
- The delivered ZIP was extracted, launched with Python/Node removed from PATH,
  normally closed, relocated and reopened with the same isolated test profile.
- Authenticated /health, /ready and /viewer: HTTP 200. Unauthenticated health
  access: 401. Disabled sync: 403. Foreign navigation rejected.
- Earth search, 18 named asteroid references, Mare Tranquillitatis search,
  right-drag lunar camera, clock pause/resume, IndexedDB writes and JSON round
  trips passed. Bookmark and exact lunar coordinates survived process restart.
- Invalid imports preserved the records. All 163 program files remained unchanged.
- No uncaught page errors or external page/data requests during the rehearsal.
  No live CelesTrak catalog request was made; its optional control remains enabled.

The focus-emulated native WebView2 drag measured approximately 5.6 ms median and
5.7 ms p95 frame intervals on this host. This is a narrow host measurement, not
an end-to-end latency/FPS guarantee or proof about another GPU. The captured Moon
image was inspected. Native Save/Open dialogs were NOT exercised by this automation.

Evidence: `pilot-data/release-review/release-candidate-20261125/` and
`pilot-data/desktop-rehearsals/release-20261125-profile/`. These ignored test
profiles, logs and screenshots are not part of either deliverable.

## Accuracy and remaining conditions

The default planetary model remains approximate, including its Earth/EMB
compatibility limitation. Bundled Moon/asteroid references are explicitly fixed
epoch, not current positions. No high-precision provider is activated. Six legacy
stellar illustrations remain scientifically unverified, despite improved warnings.
Historical texture-conversion details and original retrieval dates remain unknown;
that disclosed history is not being turned into another feature prerequisite.

Microsoft redistribution entitlement/downstream conditions are not established.
See [the recipient information](windows-recipient-information.md), the preserved
version-specific Python Windows notice and [the component review](windows-distribution-review.md).
Technical byte matching is not a grant of rights. No paid product, trial or new
agreement is required or accepted by this preparation.

The next action is the existing START-HERE.html laptop checklist, not more features.
Return pass/fail and exact errors without sharing personal profiles or annotations.
