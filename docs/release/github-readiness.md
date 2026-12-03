# GitHub release preparation

Current November 25 result: [rebuilt candidate, evidence and remaining owner gates](windows-release-candidate.md).
The notes below preserve the earlier source-boundary decisions and historical tests.

November 19, 2026. The target is a standalone SSV GitHub repository with a separate
self-contained Windows download. No website, hosting bill, new visualization,
tutorial, account creation, push or publication is part of this preparation.

## Concrete source boundary

scripts/prepare-github-source.py creates a new project-only source directory and
deterministic ZIP from the explicit sorted docs/release/source-export-files.json
list. It never reads Git history or includes the parent repository. The output
contains source, tests, lockfiles, approved-for-review runtime asset candidates,
original notices and documentation. It is NOT yet a statement that every imported
asset is cleared for public redistribution.

It refuses linked/reparse inputs, traversal, environments, caches, raw inputs,
kernels, binaries, databases, logs, private configuration, oversized files and
selected high-confidence secret patterns. Findings report paths/lines/rules, never
matched credential values. Unlisted files are not copied or read by the exporter.
This is defense in depth, not a complete secret detector or legal audit.
Five intentional security-test fixtures are exempted by exact path, rule and
line SHA-256 with a recorded reason. Changed or stale exceptions fail closed;
there is no blanket exemption for tests or documentation. Private owner planning,
maintenance handoffs and unsent permission drafts are explicitly excluded.

Scientific inputs are also bound to docs/release/scientific-assets.json before
any output is written. Changed hashes, missing/duplicate entries and unreviewed
physical assets fail the export; open scientific findings are carried into the
receipt, not treated as publication approval. Removing the review index cannot
bypass this check when physical scientific assets are included.

```powershell
.\backend\.venv\Scripts\python.exe scripts/prepare-github-source.py --output pilot-data/github-source/review-NEW
```

The output has Star-System-Viewer/, Star-System-Viewer-source.zip and
source-review.json with every relative path, size, SHA-256 and material category.
An identical file set produces an identical archive; this does not promise
reproducible compiled Windows binaries. Existing outputs are never overwritten.
No dependencies, Windows binaries, owner caches or private drafts are copied.

Add intentional new public files to the explicit manifest during review; new files
do not become distributable just because they are untracked or not gitignored.
Do not copy pilot-data or the parent's .git folder into a new GitHub repository.
Source snapshots have no inherited history. Any later history export is a separate
review, not something to accomplish by rewriting or deleting the existing history.

## Finite remaining gates

| Gate | Current state |
| --- | --- |
| Apache-2.0 on first-party code | Present; source retains upstream exceptions/notices |
| Explicit SSV-only source snapshot | Implemented; actual export validation recorded below after execution |
| Build/test discovery without the maintainer's editable install | Backend pythonpath now explicit; validate both environments and isolated source |
| Scientific-data/public-asset redistribution scope | [Source review](scientific-asset-review.md): selected NASA/USGS/JPL reuse basis documented; lunar UTF-8 corrected November 25; six legacy stellar illustrations now disclose unknown epochs and fixed offsets; missing source history/terms and texture reproduction remain disclosed |
| Windows dependency/native notice closure | [Component review complete](windows-distribution-review.md): 31 components, 73 original notice/provenance files, 56 native dependency matches; [recipient packaging implemented](windows-recipient-packaging.md); Microsoft distribution basis/downstream terms remain |
| Windows acceptance on separate laptop, native Save/Open dialogs | Pending; host tests are not a substitute |
| GitHub destination, private security-reporting setup, owner approval | Not yet configured or approved for publication |

Tutorials, a redesigned UI, terrain, a larger star map, monetization, a signing
purchase and an auto-updater are not prerequisites for source publication. An
unsigned Windows download must disclose its status and supported prerequisites;
do not suggest bypassing security warnings. No software can be promised bug-free.

## Verify the snapshot, not only the working tree

### Fixed finish line, November 25

1. Lunar source text correction: implemented; include corrected labels in final package.
2. Six legacy stellar records: disclosure implemented for new output and old cache reads; source rows/epochs remain unknown, not fabricated.
3. Rebuild/test the final source/download pair. Windows runtime distribution terms remain a separate binary-release requirement; technical checks cannot establish those terms.
4. Record separate-machine/native-dialog acceptance independently of source publication. No acceptance result is assumed.

Do not add terrain, neighborhood expansion, redesigns or new visualization features
to these release prerequisites. Unknown historic texture-conversion details are a
disclosed reproducibility limitation, not a new feature project. Additional work is
justified only by an actual release-blocking defect or a new explicit owner request.

### Source verification

From the exported source root, use an existing compatible Python environment
without modifying its installation:

```powershell
$Python = 'C:\path\to\existing-environment\python.exe'
& $Python -m pytest backend/tests -q
Push-Location backend
try { & $Python -m app.release_checks } finally { Pop-Location }
```

Run the asset command from backend/, so app resolves to this snapshot. An
uninstalled checkout must use its own app/ source, not the owner's installed copy.
For frontend validation use pnpm's frozen lockfile; a test may reuse an isolated
copy of already-installed dependencies without including them in the source ZIP.
Document kernel/platform skips and do not label them high-precision validation.

## Session evidence

The full working Python 3.12 and isolated release Python 3.14 suites each passed
985 tests (46.50 s / 45.35 s) before the last two internal-document rejection cases
were added. The final exporter suite passes all 24 cases, including those additions.
The first extracted source snapshot passed 888 tests with 94 skips: local kernels
and build/runtime inputs were deliberately not shipped. This is not new DE440s
accuracy certification. The final artifact's exact outcome belongs in the separate
validation.json receipt beside its archive, avoiding a self-referential ZIP hash.

The extracted source passed 87 standalone JavaScript tests, 11 React tests, the
translation check, TypeScript and Vite production build. Its 37 runtime assets
include 9,085 lunar features; asset and license-document consistency checks passed.
The existing 500 kB build warning is unchanged (main chunk measured 702.18 kB).
Existing JS dependencies were linked only into a disposable test checkout, never
the source ZIP. This is not a fresh dependency-install claim.

Failures retained in local evidence and corrected: clean-checkout Python import
discovery, a missing tsconfig.node.json export input, and BOM/newline assumptions
in new tests. The pnpm wrapper attempted an install preflight and stopped on its
esbuild script-approval policy. No approval/policy change was made; the equivalent
existing Node test/TypeScript/Vite commands passed directly. No new runtime or
astronomy dependency was requested.

Ignored evidence: pilot-data/release-review/github-preparation-20261119/. The
source snapshot and per-file receipt live under pilot-data/github-source/.
Only the reviewed source ZIP/tree is proposed for eventual publication, not these
working evidence directories. No history, commit, remote repository or upload was
created. The existing Windows ZIP and private science database remain unchanged.

The partial family-kit edits earlier this session were redirected by the owner;
no family-kit native rehearsal or new Windows build was performed in this slice.
