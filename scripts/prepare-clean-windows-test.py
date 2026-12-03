"""Stage the already-validated candidate; never install Windows or create a VM."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "pilot-data/desktop-builds/windows-20261118-family-a/Star-System-Viewer.zip"
# Bind the test kit to the already-tested binary, not to the newest directory name.
EXPECTED_SHA256 = "8d6beedb4bcd2ec63647440e97109947795203d56eb02de774c06e2b3d9c52b2"
ACCEPTANCE_CONTRACT = "family-reference-28-offline-v1"


def stage(output: Path, *, root: Path = ROOT, archive: Path = CANDIDATE,
          expected_sha256: str = EXPECTED_SHA256) -> dict:
    for path in (root, output, archive):
        if any(part.lower().startswith("onedrive") for part in path.parts):
            raise ValueError("Use local paths outside OneDrive.")
    root, output, archive = root.resolve(), output.resolve(), archive.resolve(strict=True)
    for path in (root, output, archive):
        if any(part.lower().startswith("onedrive") for part in path.parts):
            raise ValueError("Use local paths outside OneDrive.")
    if not output.is_relative_to(root / "pilot-data/clean-windows"):
        raise ValueError("Use a new directory under pilot-data/clean-windows.")
    if not archive.is_relative_to(root / "pilot-data/desktop-builds"):
        raise ValueError("Candidate must be a project-local desktop build.")
    with archive.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected_sha256:
        raise ValueError("Candidate checksum differs from the validated artifact; do not stage it.")
    # A matching archive is necessary, but also reject unsafe extraction paths.
    with ZipFile(archive) as bundle:
        seen = set()
        for member in bundle.infolist():
            path = member.filename.replace("\\", "/")
            if (not path.startswith("Star-System-Viewer/") or ".." in path.split("/")
                    or ":" in path or "\0" in path
                    or any(part in {"", "."} or part.endswith((".", " ")) for part in path.rstrip("/").split("/"))
                    or path.rstrip("/").casefold() in seen
                    or (member.external_attr >> 16) & 0o170000 == 0o120000):
                raise ValueError("Unsafe archive member.")
            seen.add(path.rstrip("/").casefold())
    output.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(archive, output / "Star-System-Viewer.zip")
    shutil.copyfile(root / "scripts/clean-windows-acceptance.ps1", output / "Run-Acceptance.ps1")
    shutil.copyfile(root / "docs/desktop-family-acceptance.md", output / "READ-ME.md")
    report = {
        "schema_version": 2, "candidate_sha256": actual,
        "candidate_bytes": archive.stat().st_size,
        "acceptance_contract": ACCEPTANCE_CONTRACT,
        "automated_source_downloads": False,
        "state": "prepared_only_not_a_clean_machine_test",
        "contains": ["validated unsigned application ZIP", "PowerShell test runner", "instructions"],
        "excludes": ["Windows ISO", "VM software", "owner cache", "private saved places", "credentials"],
    }
    (output / "expected-artifact.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(stage(args.output), indent=2))
