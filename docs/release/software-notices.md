# Release-image software notice inventory

The release-only command app.release_notices collects evidence from the installed
Linux image, not from the Windows development environment or a dependency-name
list. It does not import the application, open SQLite, download packages or contact
astronomy providers. No new dependencies are required.

**October 5-6 status:** the collector ran successfully in the new October 5 Linux
release image, with networking disabled. It inventoried 19 Python distributions,
87 Debian packages and 153 notice files with no collection issues. All exported
file/archive hashes were verified. The same image passed offline startup,
HTTP/browser, restart and backup/recovery checks, with final process-restart
persistence and cleanup completed October 6. Both recent CelesTrak safeguards are
included. See the
[exact artifact, evidence and remaining gates](../public-pilot-validation.md).
This supersedes the October 3 engine blocker; it is not legal clearance.

## What is collected

- Installed Python distribution names/versions and their verbatim License,
  License-Expression and License-File metadata.
- Notice files named in each distribution's installed file manifest, including
  vendored notices when shipped there and explicitly declared unusual filenames.
- The installed Python runtime's LICENSE.txt.
- Installed Debian package names/versions, package copyright files, and the
  common-license texts those files may reference.
- Complete original notice bytes, SHA-256 hashes, file sizes and explicit issues.

[Python's distribution metadata API](https://docs.python.org/3/library/importlib.metadata.html)
distinguishes installed distributions from import packages and can report a missing
file manifest. SSV treats missing manifests as incomplete evidence.
[PyPA core metadata](https://packaging.python.org/en/latest/specifications/core-metadata/#license-file-multiple-use)
defines the declared license fields; SSV copies those declarations, not a guessed
license based on a package name.

Output is a new directory containing inventory.json and notice-texts.zip.
The ZIP retains original file bytes; the JSON hashes both the archive and its
individual notice files. Existing output directories are never overwritten.
The collector permits at most 5,000 files, 8 MiB per file and 64 MiB of notice bytes.
Path traversal and resolved paths outside the relevant source root are rejected.

| Exit | Meaning |
| --- | --- |
| 0 | Inventoried within the stated scope; NOT legal clearance |
| 2 | Evidence exported, but missing/unsafe/incomplete notices need review |
| 1 | Collection/export failed or was run outside Linux; no completed result |

Metadata from an installed wheel does not prove compliance by itself. Review
bundled native-library terms, modifications/source obligations where applicable,
runtime/base-OS notices, and actual distribution plans. Unlisted or unusually
located notices can be missed. This is not a complete SBOM or vulnerability scan.
It does not choose a license for SSV, grant astronomy-data publication rights,
or cover the separately built React client.

## Repeatable collection

Use the project root in PowerShell. The local Docker Linux engine must already be
ready. The [pilot runbook](../public-pilot.md) describes engine preflight, build
cost/disk estimates, cache recovery and HTTP/browser tests.
If the engine times out, stop here. Do not reset Docker data, reinstall it or build
against an unintended remote context. The documented
[Docker Desktop start command](https://docs.docker.com/reference/cli/docker/desktop/start/)
can start an already-installed desktop, but its success is not engine readiness.

These commands create a uniquely named LOCAL image/container/volume. They do not
publish an image, mount the owner's database or expose a port. Building may download
the already pinned base/dependencies. The inventory container has no network.
Run once per chosen release artifact:

~~~powershell
$ErrorActionPreference = "Stop"
.\backend\.venv\Scripts\python.exe scripts/check-container-runtime.py --context desktop-linux
if ($LASTEXITCODE -ne 0) { throw "Linux engine unavailable; stop" }
$run = "ssv-notices-" + [guid]::NewGuid().ToString("N")
$image = $run + ":local"
$volume = $run + "-data"
$evidence = Join-Path $PWD ("pilot-data/reviews/" + $run)
New-Item -ItemType Directory -Path $evidence -ErrorAction Stop | Out-Null
docker --context desktop-linux build -t $image .
if ($LASTEXITCODE -ne 0) { throw "Image build failed" }
docker --context desktop-linux image inspect --format '{{.Id}}' $image | Set-Content (Join-Path $evidence "image-id.txt")
if ($LASTEXITCODE -ne 0) { throw "Image identification failed" }
docker --context desktop-linux volume create --label "ssv.rehearsal=$run" $volume
if ($LASTEXITCODE -ne 0) { throw "Volume creation failed" }
docker --context desktop-linux run --name $run --label "ssv.rehearsal=$run" --network none --read-only --tmpfs /tmp:rw,noexec,nosuid,size=16m --cpus 1 --memory 1g --pids-limit 128 --cap-drop ALL --security-opt no-new-privileges --mount "type=volume,source=$volume,target=/var/data" $image python -m app.release_notices --output /var/data/software-notices
$inventoryExit = $LASTEXITCODE
if ($inventoryExit -notin @(0, 2)) { throw "Inventory failed; inspect the named test container" }
docker --context desktop-linux cp ($run + ":/var/data/software-notices") (Join-Path $evidence "software-notices")
if ($LASTEXITCODE -ne 0) { throw "Evidence export failed" }
Write-Output "Inventory exit=$inventoryExit; review evidence in $evidence"
~~~

Keep the exact image ID with the report: the report cannot authenticate its own
container image. Verify exported hashes before relying on it. Inspect every issue;
do not turn exit 2 into a green release gate. This workflow was exercised on the
October 5 Linux amd64 image. Repeat it for every chosen release artifact;
an earlier image's evidence does not validate a changed image or another platform.

The stopped inspection container and labelled volume are retained intentionally.
After preserving evidence, remove only that run's exact names if no longer needed;
never use a global Docker prune. Do not expose the raw archive through /assets or
commit generated packages/archives. Keep original notices inside the release image
as well as any required distribution materials; this export does not replace them.

Then use the SAME image for the runbook's offline empty-cache check, non-root
seed restore, loopback HTTP/browser checks, restart and backup/recovery rehearsal.
Do not equate inventory success with those operational checks.

## Tests

~~~powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_release_notices.py -q
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
~~~

Tests use synthetic notices, not copied host-package data. They cover exact-byte
exports and hashes, overwrite refusal, missing/empty files, missing/duplicate
distributions, explicit License-File declarations, traversal/resolved-path rejection,
size budgets, bounded package-query execution and CLI exit states. They do not
stand in for inventorying the actual Linux image.
