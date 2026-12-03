"""Offline inventory of shipped notices, not a license-compliance certification.

Run inside the release image. This module neither imports the app nor opens its
database, contacts providers, installs packages, or removes upstream notices.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from importlib import metadata
import json
from pathlib import Path, PurePosixPath
import platform
import re
import subprocess
import sys
import sysconfig
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_FILES = 5000
NOTICE_NAME = re.compile(r"^(licen[cs]e|copying|copyright|notice|authors)([._-].*)?$", re.I)


def notice_candidate(path: PurePosixPath) -> bool:
    if path.suffix.lower() in {".py", ".pyc", ".so", ".dll"}:
        return False
    return bool(NOTICE_NAME.fullmatch(path.name)) or any(
        part.lower() in {"license", "licenses", "licences"} for part in path.parts[:-1]
    )


class Inventory:
    def __init__(self):
        self.files: dict[str, bytes] = {}
        self.total_bytes = 0
        self.issues: list[dict[str, str]] = []

    def issue(self, scope: str, reason: str):
        self.issues.append({"scope": scope, "reason": reason})

    def add(self, scope: str, root: Path, relative: str, archive_path: str) -> dict | None:
        logical = PurePosixPath(relative)
        archived = PurePosixPath(archive_path)
        # Metadata is data, not permission to copy arbitrary host/container files.
        if (logical.is_absolute() or archived.is_absolute()
                or ".." in logical.parts or ".." in archived.parts
                or "\\" in relative or "\\" in archive_path or ":" in archive_path):
            self.issue(scope, "Unsafe notice path refused")
            return None
        try:
            source = root.joinpath(*logical.parts).resolve(strict=True)
            if not source.is_relative_to(root.resolve()) or not source.is_file():
                raise ValueError("Notice leaves its source root or is not a file")
            with source.open("rb") as stream:
                raw = stream.read(MAX_FILE_BYTES + 1)
            if not raw or len(raw) > MAX_FILE_BYTES:
                raise ValueError("Notice is empty or exceeds the file limit")
            if archive_path in self.files:
                raise ValueError("Duplicate archive path")
            if len(self.files) >= MAX_FILES or self.total_bytes + len(raw) > MAX_TOTAL_BYTES:
                raise ValueError("Notice inventory exceeds its file/byte budget")
        except (OSError, ValueError):
            self.issue(scope, "Missing, unreadable, unsafe, empty or oversized notice: " + relative)
            return None
        self.files[archive_path] = raw
        self.total_bytes += len(raw)
        return {"path": archive_path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def python_packages(inventory: Inventory, distributions) -> list[dict]:
    packages = []
    seen = set()
    for distribution in sorted(distributions, key=lambda item: item.metadata.get("Name", "").lower()):
        name = distribution.metadata.get("Name", "")
        key = re.sub(r"[-_.]+", "-", name).lower()
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", key) or key in seen:
            inventory.issue("python", "Invalid or duplicate installed distribution name")
            continue
        seen.add(key)
        declared = distribution.metadata.get_all("License-File") or []
        recorded = distribution.files
        if recorded is None:
            inventory.issue(name, "Installed file manifest is unavailable")
        notices = []
        metadata_notices = set()
        for file in sorted(recorded or [], key=str):
            path = PurePosixPath(str(file))
            metadata_path = next((
                "/".join(path.parts[index + 1:]) for index, part in enumerate(path.parts)
                if part.endswith((".dist-info", ".egg-info"))
            ), None)
            explicitly_declared = metadata_path in declared or any(
                metadata_path == "licenses/" + value for value in declared
            )
            if not notice_candidate(path) and not explicitly_declared:
                continue
            result = inventory.add(name, Path(distribution.locate_file("")), str(path), f"python/{key}/{path}")
            if result:
                notices.append(result)
                if metadata_path:
                    metadata_notices.add(metadata_path)
        if not notices:
            inventory.issue(name, "No shipped notice files were found; metadata labels alone are not notice text")
        for file in declared:
            if file not in metadata_notices and "licenses/" + file not in metadata_notices:
                inventory.issue(name, "Declared License-File was not preserved: " + file)
        packages.append({
            "name": name, "version": distribution.version,
            "license_expression": distribution.metadata.get("License-Expression"),
            "license_metadata": distribution.metadata.get("License"),
            "declared_license_files": declared, "notice_files": notices,
        })
    return packages


def debian_package_rows(run=subprocess.run) -> list[dict]:
    result = run(
        ["dpkg-query", "-W", "-f=${binary:Package}\t${Version}\t${db:Status-Status}\n"],
        capture_output=True, text=True, check=True, timeout=30,
    )
    packages = []
    for row in result.stdout.splitlines():
        name, version, status = row.split("\t")
        if status != "installed":
            continue
        if not re.fullmatch(r"[a-z0-9][a-z0-9+.-]*(?::[a-z0-9-]+)?", name):
            raise ValueError("Unexpected Debian package name")
        packages.append({"name": name, "version": version})
    if not packages:
        raise ValueError("Debian installed-package inventory is empty")
    return sorted(packages, key=lambda item: item["name"])


def collect_notices(distributions, *, stdlib_root: Path, share_root: Path, os_packages: list[dict]) -> tuple[dict, dict[str, bytes]]:
    inventory = Inventory()
    packages = python_packages(inventory, distributions)
    if not packages:
        inventory.issue("python", "No installed Python distributions were inventoried")
    python_notice = inventory.add("python-runtime", stdlib_root, "LICENSE.txt", "runtime/python/LICENSE.txt")
    operating_system = []
    for package in os_packages:
        name = package["name"].split(":")[0]
        if not re.fullmatch(r"[a-z0-9][a-z0-9+.-]*", name):
            inventory.issue("operating-system", "Unsafe package name refused")
            continue
        # Debian documentation symlinks can refer to another installed package.
        # Keep the logical package path but permit only targets below /usr/share.
        relative = f"doc/{name}/copyright"
        notice = inventory.add(package["name"], share_root, relative, f"debian/{name}/copyright")
        operating_system.append({**package, "notice_file": notice})
    common = []
    common_root = share_root / "common-licenses"
    if common_root.is_dir():
        for path in sorted(common_root.iterdir()):
            if path.is_file():
                notice = inventory.add("debian-common", share_root, f"common-licenses/{path.name}", f"debian/common-licenses/{path.name}")
                if notice:
                    common.append(notice)
    if not common:
        inventory.issue("debian-common", "Common license texts were not found")
    if not operating_system:
        inventory.issue("operating-system", "No installed OS packages were inventoried")
    report = {
        "schema_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "needs_review" if inventory.issues else "inventoried",
        "environment": {"system": platform.system(), "machine": platform.machine(), "python_version": platform.python_version()},
        "python_runtime_notice": python_notice, "python_packages": packages,
        "os_packages": operating_system, "common_license_files": common,
        "notice_file_count": len(inventory.files), "notice_bytes": inventory.total_bytes,
        "issues": inventory.issues,
        "limits": [
            "Notice-file inventory, not legal clearance, a vulnerability scan or a complete SBOM.",
            "License labels are copied from installed metadata, not inferred or relicensed.",
            "Python RECORD-listed notice files include vendored notices where shipped; unlisted files may be missed.",
            "Debian copyright/common-license texts require human review, including bundled native libraries.",
            "SSV code licensing, astronomy-data terms and the separately built React client are outside this inventory.",
            "Record the exact Docker image ID separately; this report alone cannot authenticate an image.",
        ],
    }
    return report, inventory.files


def write_inventory(output: Path, report: dict, files: dict[str, bytes]):
    output.mkdir(parents=True, exist_ok=False)  # Never overwrite an earlier review.
    archive = output / "notice-texts.zip"
    with ZipFile(archive, "x", compression=ZIP_DEFLATED) as bundle:
        for name, raw in sorted(files.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100444 << 16
            bundle.writestr(info, raw)
    report = {**report, "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest()}
    with (output / "inventory.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New operator-controlled directory, normally below /var/data.")
    args = parser.parse_args()
    if platform.system() != "Linux":
        parser.exit(1, "Run this inventory inside the Linux release image, not the Windows development environment.\n")
    try:
        report, files = collect_notices(
            metadata.distributions(), stdlib_root=Path(sysconfig.get_path("stdlib")),
            share_root=Path("/usr/share"), os_packages=debian_package_rows(),
        )
        write_inventory(args.output, report, files)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Notice inventory failed ({type(error).__name__}); no compliance result is established.\n")
    print(json.dumps({key: report[key] for key in ("status", "notice_file_count", "notice_bytes", "issues")}, indent=2))
    return 2 if report["issues"] else 0


if __name__ == "__main__":
    sys.exit(main())
