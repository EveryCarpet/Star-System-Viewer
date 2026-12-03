# Apache-2.0 adoption and distribution boundary

SSV-authored code is licensed under Apache-2.0. This does not grant permission
to redistribute third-party material or private working-tree contents.
No commit, push, deployment, new account or upstream permission request occurred.

Follow-up completed 2026-10-28: the missing proxy_tools notice and the exact
WebView2 SDK notices are preserved, and artifact-bound Windows dependency
auditing is implemented. See [current evidence and remaining native review](windows-notice-audit.md).
The October 26 validation numbers below remain historical results.

## What changed

- Root LICENSE is the complete Apache text from
  https://www.apache.org/licenses/LICENSE-2.0.txt
  SHA-256: cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30.
- NOTICE identifies SSV. LICENSING.md defines first-party scope without
  relicensing dependencies, upstream tables, imagery, catalogs or user content.
- THIRD_PARTY_NOTICES.md records source credits and unresolved notice/rights
  work. It is not a complete bundled-dependency notice collection.
- backend/pyproject.toml declares Apache-2.0 and four explicit license files.
  Byte-identical backend copies support standalone Python source/wheel builds.
  The setuptools build-tool minimum is now 77.0.3 for modern SPDX/license-file
  metadata. The installed 84.0.0 was used; no dependency was downloaded,
  installed or updated. Runtime dependency ranges are unchanged.
- frontend/package.json declares Apache-2.0 and remains private. A build-only
  Vite plugin emits the four root documents without changing development-server
  filesystem permissions, rendering, chunking or warning thresholds.
- Future Windows builds include/verify the documents next to the executable.
  They fail if a required document is absent or differs from its build input.
  Existing dependency-notice collection remains separate.
- Docker's exact allowlist and COPY instruction include these documents in /app.
  The container was not rebuilt in this session; its changes have static tests.
- release_licensing.py checks canonical text, complete document sets, byte
  identity and unsafe/missing inputs without fetching data or opening a database.
- distribution-boundary.json is an initial classification with explicit open
  gates and asset hashes, not a release exporter, complete inventory or clearance.

The selected build-tool metadata format is documented by
[setuptools](https://setuptools.pypa.io/en/latest/userguide/pyproject_config.html).
The [Apache license](https://www.apache.org/licenses/LICENSE-2.0) is authoritative;
these project notes do not replace its terms.

## Validation

| Check | Observed result |
| --- | --- |
| Focused pre-edit packaging/notice baseline | 45 passed |
| Focused packaging/notice/licensing checks | 66 passed |
| Complete Python suite | 751 passed in 39.27 seconds |
| Node unit tests using node:test | 76 passed |
| React simulation/search tests | 9 passed |
| Installed Python dependency consistency | pip check passed |
| Production React build, including TypeScript | Passed; all four emitted legal documents byte-identical to root |
| Python source archive and wheel | Built offline using installed setuptools from an isolated copy of current app source, metadata, README and legal documents |
| Actual archive inspection | Apache-2.0 License-Expression present; all four license files match canonical bytes in both formats |
| Runtime asset checks | 34 assets, 9,085 lunar features; passed |
| Previously tested Windows ZIP and science cache | SHA-256 unchanged |

The Python build rehearsal intentionally stages only app Python sources and
packaging inputs. It tests real archive/metadata behavior, not a complete
GitHub release export or a standalone viewer installation from that wheel.
The wheel does not bundle all viewer assets or third-party runtime dependencies.
The React main chunk remains 700.83 kB (192.27 kB gzip). Its existing 500 kB
warning is still visible. No renderer source or astronomy algorithm was changed.
No new visual/native-dialog test or clean-laptop claim is made by these checks.

Local, ignored evidence: pilot-data/release-review/apache-20261026/ contains
pre-edit snapshots, pytest.txt, javascript.txt, react-tests.txt,
frontend-build.txt, python-package-build.txt and artifact-verification.json.
Do not publish this working evidence directory as part of the application.

## Repeatable checks

From the SSV project root in PowerShell:

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
.\backend\.venv\Scripts\python.exe -m pip check
$tests = @(Get-ChildItem scripts -Filter '*.test.mjs' |
    Where-Object { (Get-Content $_.FullName -Raw).Contains('node:test') } |
    ForEach-Object FullName)
node --test @tests
pnpm --dir frontend run test
pnpm --dir frontend run build
Push-Location backend
try {
    .\.venv\Scripts\python.exe -m app.release_licensing
    .\.venv\Scripts\python.exe -m app.release_licensing --package ../frontend/dist
    .\.venv\Scripts\python.exe -m app.release_checks
} finally {
    Pop-Location
}
~~~

After an intentional root legal-document edit, synchronize package copies:

~~~powershell
Copy-Item -LiteralPath LICENSE,NOTICE,LICENSING.md,THIRD_PARTY_NOTICES.md -Destination backend
~~~

Then repeat tests and relevant builds; never hand-edit only a backend copy.
The checker saying "passed" means the SSV documents match, not legal clearance.
It explicitly reports release_authorized as false.

## Preserved artifacts

The earlier Windows candidate is deliberately unchanged:
pilot-data/desktop-builds/windows-20261012-d/Star-System-Viewer.zip
SHA-256 bccab846720b713bdc8e5005a62d4eecb52159aea7833081bf59bb53a3a8be48.
It predates these files. Do not describe that ZIP as containing the new notices.
Build a new candidate in a new directory and revalidate before distributing it.

The owner cache backend/sol_system_viewer.sqlite3 remains unchanged:
SHA-256 1d117bf8cf829a98c70aa8fdbf6532fe270041a9da1c911a2ca874ce76d449c7.
Private profiles, pins, originals and old acceptance evidence were not migrated.
The old-laptop/native-dialog test remains deferred at the owner's request.

## Remaining release gates

1. Reconcile the exact Windows binary dependency closure with its original
   licenses, including the missing proxy_tools 0.1.0 notice and native components.
   Inventory React's redistributed dependencies separately.
2. Review upstream scientific material for the actual source/application scope,
   including embedded JPL tables/reference fixtures and legacy star records.
   Preserve the documented Moon reuse basis while closing reproduction gaps;
   do not invent retrieval timestamps or treat request pacing as permission.
3. Prepare a precise SSV-only source export and inspect secrets, personal paths,
   private data and any proposed history. The parent repository is not that export.
4. Build/revalidate a new license-bearing candidate. Complete deferred
   laptop/native Open/Save checks, including close/reopen and backup recovery.
5. Add concise contributor/reporting/security instructions and a release/version
   checklist; obtain owner approval of the exact GitHub contents and destination.
6. Only after first-run reliability, run a small consenting stranger usability
   cohort. Hosting, terrain and major visual features are not prerequisites.

**Current next step:** finish the remaining native-component notice ledger
identified by the [Windows audit](windows-notice-audit.md). The proxy_tools
missing-text recovery is complete; its upstream metadata discrepancy remains
explicit. Do not publish or rebuild the historical candidate as a shortcut.
