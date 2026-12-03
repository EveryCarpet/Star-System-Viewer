"""Verify a pinned Windows notice review without running binaries or changing them."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from .release_checks import file_sha256
from .windows_release_notices import relative_file, native_members

ROOT = Path(__file__).resolve().parents[2]
POLICY = "third_party/windows-distribution/review.json"
MAX_NOTICE_BYTES = 8 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024


def read_json(path: Path) -> dict:
    if not 0 < path.stat().st_size <= 4 * 1024 * 1024:
        raise ValueError("Review JSON exceeds its size budget.")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def review(root: Path, package: Path, *, policy_relative: str = POLICY) -> tuple[dict, str]:
    root = root.resolve(strict=True)
    # Refuse lexical escape/cloud paths before attempting to open inputs.
    package = Path(os.path.abspath(package))
    if (not package.is_relative_to(root) or any(p.lower().startswith("onedrive") for p in package.parts)
            or not package.resolve(strict=True).is_relative_to(root)):
        raise ValueError("Use an existing project-local Windows package.")
    policy = read_json(relative_file(root, policy_relative))
    if policy.get("schema_version") != 1 or policy.get("publication_authorized") is not False:
        raise ValueError("Unsupported review policy; this tool cannot approve publication.")
    artifact = policy["artifact"]
    for name, expected in artifact["pinned_files"].items():
        if file_sha256(relative_file(package, name)) != expected:
            raise ValueError("Package differs from the reviewed artifact: " + name)
    manifest = read_json(relative_file(package, "package-manifest.json"))
    # Verify all manifest files, not just license text attached to an arbitrary EXE.
    for name, item in manifest["files"].items():
        path = relative_file(package, name)
        if path.stat().st_size != item["bytes"] or file_sha256(path) != item["sha256"]:
            raise ValueError("Packaged file differs from its manifest: " + name)
    audit = read_json(relative_file(package, "bundled-software-notices/inventory.json"))
    archive = relative_file(package, "bundled-software-notices/notice-texts.zip")
    if file_sha256(archive) != audit["archive_sha256"]:
        raise ValueError("Notice archive differs from its audit.")
    packages = {row["name"]: row["version"] for row in audit["python_packages"]}
    if len(packages) != len(audit["python_packages"]) or packages != policy["package_versions"]:
        raise ValueError("Dependency membership/version changed; review again.")
    natives = {row["path"].casefold() for row in audit["collected_files"] if row["native"]}
    if native_members(package) != natives:
        raise ValueError("Native membership changed; review again.")
    actual_files = {path.relative_to(package).as_posix() for path in package.rglob("*") if path.is_file()}
    if actual_files != set(manifest["files"]) | {"package-manifest.json"}:
        raise ValueError("Unexpected or missing package files.")
    files, total = {}, 0
    with ZipFile(archive) as bundle:
        entries = bundle.infolist()
        if len(entries) > 500 or len({item.filename.casefold() for item in entries}) != len(entries):
            raise ValueError("Duplicate or excessive notice members.")
        for item in entries:
            name = item.filename
            logical = PurePosixPath(name)
            if (logical.is_absolute() or "\\" in name or ":" in name
                    or any(p in {"", ".", ".."} for p in name.split("/"))
                    or item.is_dir() or (item.external_attr >> 16) & 0o170000 == 0o120000
                    or not 0 < item.file_size <= MAX_NOTICE_BYTES):
                raise ValueError("Unsafe/oversized notice archive member.")
            total += item.file_size
            if total > MAX_TOTAL_BYTES:
                raise ValueError("Notice archive exceeds its total budget.")
            raw = bundle.read(item)
            files[name] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    if files != policy["notice_files"] or len(files) != audit["notice_file_count"]:
        raise ValueError("Original notice membership/content changed; review again.")
    covered = set()
    for component in policy["components"]:
        paths = component["notice_paths"]
        if not paths or any(name not in files for name in paths):
            raise ValueError("Component notice evidence missing: " + component["id"])
        covered.update(paths)
    if covered != set(files):
        raise ValueError("Some preserved notices lack a component review entry.")
    wheel_matches = {(row["path"].casefold(), row["sha256"])
                     for wheel in audit["native_wheel_review"]["reviewed_wheels"] for row in wheel["native_files"]}
    native_sources = []
    for row in audit["collected_files"]:
        if not row["native"] or row["path"] == "Star-System-Viewer.exe":
            continue
        provenance = ("verified_python_archive" if row.get("runtime_source_verified") else
                      "verified_dependency_wheel" if (row["path"].casefold(), row["sha256"]) in wheel_matches else
                      "unverified")
        if provenance == "unverified":
            raise ValueError("Missing upstream provenance for a bundled native file.")
        native_sources.append({"path": row["path"], "sha256": row["sha256"], "provenance": provenance})
    report = {
        "schema_version": 1, "status": "notice_evidence_verified_release_conditions_open",
        "release_authorized": False, "artifact": artifact,
        "dependency_packages": len(packages), "preserved_notice_files": len(files),
        "verified_native_dependency_files": len(native_sources), "native_sources": native_sources,
        "components": policy["components"], "open_actions": policy["open_actions"],
        "limits": "Exact notice/provenance coverage, not a legal opinion, security scan or publication approval.",
    }
    return report, render_guide(report)


def render_guide(report: dict) -> str:
    """Render review evidence, including any separately verified packaging actions."""
    artifact = report["artifact"]
    lines = ["# Windows dependency notice review", "",
             "Original notices and native provenance verified. Release conditions remain open.", "",
             "This report applies only to executable SHA-256:", "`" + artifact["pinned_files"]["Star-System-Viewer.exe"] + "`", "",
             "SSV-authored code remains Apache-2.0. These dependencies keep their own terms.",
             "Original files are in bundled-software-notices/notice-texts.zip beside the application.",
             "Keep that entire archive. This index does not replace its original text.", "",
             "## Components", ""]
    for item in report["components"]:
        lines.extend(["### " + item["id"], item["review_note"], "",
                      "Original evidence: " + ", ".join("`" + path + "`" for path in item["notice_paths"]), ""])
        if item.get("source_url"):
            lines.extend(["Upstream source: " + item["source_url"], ""])
    if report.get("completed_actions"):
        lines.extend(["## Completed packaging actions", ""])
        lines.extend("- " + item for item in report["completed_actions"])
        lines.append("")
    lines.extend(["## Remaining release actions", ""])
    for item in report["open_actions"]:
        lines.extend(["- " + item["id"] + ": " + item["action"]])
    lines.extend(["", report["limits"], ""])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = Path(os.path.abspath(args.output))
    if (not output.is_relative_to(ROOT / "pilot-data/release-review")
            or not output.resolve().is_relative_to(ROOT / "pilot-data/release-review")):
        parser.error("Use a NEW project-local pilot-data/release-review directory.")
    if output.exists():
        parser.error("Preserve prior evidence; output already exists.")
    report, guide = review(ROOT, args.package)
    output.mkdir(parents=True, exist_ok=False)
    (output / "review.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (output / "DEPENDENCIES.md").write_text(guide, encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("status", "dependency_packages", "preserved_notice_files", "verified_native_dependency_files", "open_actions")}, indent=2))
    return 2  # Distinguish verified evidence with open conditions from clearance.


if __name__ == "__main__":
    raise SystemExit(main())
