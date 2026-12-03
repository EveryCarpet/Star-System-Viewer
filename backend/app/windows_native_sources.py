"""Offline wheel-to-bundle evidence, not legal clearance or binary execution.

Use only a trusted local artifact audit and separately retrieved PyPI metadata.
No archive is extracted, installed or imported. No network calls are made.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import urlsplit
from zipfile import ZipFile

from .release_checks import file_sha256

MAX_ARCHIVE_BYTES = 32 * 1024 * 1024
MAX_MEMBER_BYTES = 32 * 1024 * 1024
MAX_EXPANDED_BYTES = 256 * 1024 * 1024
MAX_METADATA_BYTES = 2 * 1024 * 1024


def package_key(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def read_json(path: Path) -> dict:
    if not 0 < path.stat().st_size <= MAX_METADATA_BYTES:
        raise ValueError("Metadata exceeds the review budget.")
    return json.loads(path.read_text("utf-8-sig"))


def safe_member(name: str) -> str:
    if (not isinstance(name, str) or not name or "\\" in name or ":" in name
            or PurePosixPath(name).is_absolute()
            or any(part in {"", ".", ".."} for part in name.rstrip("/").split("/"))):
        raise ValueError("Unsafe archive member.")
    return name


def digest_member(archive: ZipFile, name: str) -> dict:
    info = archive.getinfo(safe_member(name))
    if not 0 < info.file_size <= MAX_MEMBER_BYTES or info.is_dir():
        raise ValueError("Archive member exceeds the review budget.")
    sha = hashlib.sha256()
    count = 0
    with archive.open(info) as stream:
        while chunk := stream.read(1024 * 1024):
            count += len(chunk)
            if count > MAX_MEMBER_BYTES:
                raise ValueError("Expanded member exceeds the review budget.")
            sha.update(chunk)
    if count != info.file_size:
        raise ValueError("Archive member size differs from its directory.")
    return {"bytes": count, "sha256": sha.hexdigest()}


def reviewed_receipts(root: Path) -> list[dict]:
    from .windows_release_notices import relative_file
    data = read_json(relative_file(root, "third_party/native-wheels/provenance.json"))
    if data["schema_version"] != 1 or not isinstance(data["receipts"], list):
        raise ValueError("Unsupported native wheel review schema.")
    return data["receipts"]


def wheel_receipt(index: dict, wheel: Path, package: str, version: str,
                  collected: list[dict], notices: dict[str, bytes]) -> dict:
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", package):
        raise ValueError("Invalid package identity.")
    if package_key(index["info"]["name"]) != package or index["info"]["version"] != version:
        raise ValueError("PyPI package/version mismatch.")
    candidates = [row for row in index["urls"] if row["filename"] == wheel.name]
    if len(candidates) != 1:
        raise ValueError("Expected one exact wheel in the PyPI response.")
    source = candidates[0]
    url = urlsplit(source["url"])
    if (url.scheme != "https" or url.hostname != "files.pythonhosted.org"
            or url.username or url.password or url.port not in {None, 443} or url.query or url.fragment
            or not url.path.endswith("/" + wheel.name) or source.get("yanked")
            or source["packagetype"] != "bdist_wheel" or not wheel.name.endswith(".whl")):
        raise ValueError("Unexpected wheel source.")
    if (not 0 < wheel.stat().st_size <= MAX_ARCHIVE_BYTES
            or wheel.stat().st_size != source["size"]
            or file_sha256(wheel) != source["digests"]["sha256"]):
        raise ValueError("Wheel size/hash differs from PyPI.")
    native = [row for row in collected if row["native"] and row["owner"] == package]
    if len({row["path"].casefold() for row in native}) != len(native):
        raise ValueError("Duplicate native bundle member.")
    prefix = "python/" + package + "/"
    selected_notices = {name: raw for name, raw in notices.items() if name.startswith(prefix)}
    if not native or not selected_notices:
        raise ValueError("Review requires actual native members and preserved notices.")
    binaries, notice_records = [], []
    with ZipFile(wheel) as archive:
        entries = archive.infolist()
        if len(entries) > 10000 or sum(row.file_size for row in entries) > MAX_EXPANDED_BYTES:
            raise ValueError("Expanded wheel exceeds the review budget.")
        names = [safe_member(row.filename).casefold() for row in entries]
        if len(set(names)) != len(names) or any(
            (row.external_attr >> 16) & 0o170000 == 0o120000 or row.flag_bits & 1 for row in entries
        ):
            raise ValueError("Duplicate, linked or encrypted archive member.")
        for row in native:
            if not row["path"].startswith("_internal/"):
                raise ValueError("Unexpected native bundle path.")
            member = row["path"].removeprefix("_internal/")
            digest = digest_member(archive, member)
            if digest != {key: row[key] for key in ("bytes", "sha256")}:
                raise ValueError("Wheel/native byte mismatch: " + row["path"])
            binaries.append({"path": row["path"], "wheel_member": member, **digest})
        for name, raw in selected_notices.items():
            member = name.removeprefix(prefix)
            digest = digest_member(archive, member)
            if digest != {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}:
                raise ValueError("Wheel/notice byte mismatch: " + name)
            notice_records.append({"path": name, "wheel_member": member, **digest})
    return {
        "schema_version": 1, "package": package, "version": version,
        "index_url": f"https://pypi.org/pypi/{package}/{version}/json",
        "wheel": {key: source[key] for key in ("filename", "url", "size")},
        "wheel_sha256": source["digests"]["sha256"],
        "native_files": sorted(binaries, key=lambda row: row["path"]),
        "notice_files": sorted(notice_records, key=lambda row: row["path"]),
        "evidence": "Exact matches to the wheel identified by the retrieved PyPI size/SHA-256.",
        "limitations": "Not a reproducible build, publisher signature verification, vulnerability review or redistribution grant.",
        "redistribution_status": "needs_review",
    }


def bind_receipts(receipts: list[dict], collected: list[dict],
                  packages: list[dict], notices: dict[str, bytes]) -> dict:
    """Bind reviewed evidence to this audit; no fetching or stale-version reuse."""
    versions = {package_key(row["name"]): row["version"] for row in packages}
    verified, seen, matched = [], set(), set()
    for receipt in receipts:
        name = receipt["package"]
        if (not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)
                or name in seen or receipt["schema_version"] != 1
                or not re.fullmatch(r"[0-9a-f]{64}", receipt["wheel_sha256"])):
            raise ValueError("Duplicate or unsupported native receipt.")
        seen.add(name)
        actual = {row["path"]: row for row in collected if row["native"] and row["owner"] == name}
        if not actual:
            continue
        if versions.get(name) != receipt["version"]:
            raise ValueError("Native dependency version requires a new wheel review: " + name)
        expected = {row["path"]: row for row in receipt["native_files"]}
        if len(expected) != len(receipt["native_files"]) or actual.keys() != expected.keys():
            raise ValueError("Native membership differs from reviewed wheel: " + name)
        for path, row in actual.items():
            safe_member(path)
            if any(row[key] != expected[path][key] for key in ("bytes", "sha256")):
                raise ValueError("Native bytes differ from reviewed wheel: " + path)
        prefix = "python/" + name + "/"
        expected_notices = {row["path"]: row for row in receipt["notice_files"]}
        actual_notices = {path: raw for path, raw in notices.items() if path.startswith(prefix)}
        if (not expected_notices or len(expected_notices) != len(receipt["notice_files"])
                or actual_notices.keys() != expected_notices.keys()):
            raise ValueError("Notice membership differs from reviewed wheel: " + name)
        for path, raw in actual_notices.items():
            row = expected_notices[path]
            if row["bytes"] != len(raw) or row["sha256"] != hashlib.sha256(raw).hexdigest():
                raise ValueError("Notice bytes differ from reviewed wheel: " + path)
        matched.update(actual)
        verified.append(receipt)
    unmatched = Counter(row["owner"] for row in collected if row["native"] and row["path"] not in matched)
    tls = [{key: row[key] for key in ("path", "bytes", "sha256", "owner")} for row in collected
           if row["path"] == "_internal/codex-rejected-cas.pem"]
    return {
        "schema_version": 1, "status": "evidence_only", "release_authorized": False,
        "pypi_matched_native_files": len(matched), "reviewed_wheels": verified,
        "not_matched_by_this_review": dict(sorted(unmatched.items())),
        "runtime_specific_tls_inputs": tls,
        "runtime_specific_tls_status": "needs_review" if tls else "not_detected",
        "limits": [
            "PyPI wheel matching is not direct Microsoft archive verification or a redistribution grant.",
            "Unmatched means outside this wheel review, not missing from other existing evidence.",
            "The selected development Python and any custom TLS policy input require separate provenance review.",
        ],
    }


def receipts_from_inputs(root: Path, evidence: dict, collected: list[dict],
                         packages: list[dict], notices: dict[str, bytes]) -> list[dict]:
    """Regenerate exact bundle receipts from recorded, local pinned wheel inputs."""
    from .windows_release_notices import relative_file
    path = relative_file(root, evidence["path"])
    if file_sha256(path) != evidence["sha256"]:
        raise ValueError("Recorded wheel input index changed.")
    data = read_json(path)
    if data["schema_version"] != 1:
        raise ValueError("Unsupported wheel input schema.")
    specs = {row["package"]: row for row in data["inputs"]}
    if len(specs) != len(data["inputs"]):
        raise ValueError("Duplicate wheel input package.")
    versions = {package_key(row["name"]): row["version"] for row in packages}
    owners = {row["owner"] for row in collected if row["native"] and row["installed_source_verified"]}
    receipts = []
    for name in sorted(owners):
        if name not in specs:
            raise ValueError("No pinned wheel input for native dependency: " + name)
        spec = specs[name]
        index = relative_file(root, spec["index"])
        if file_sha256(index) != spec["index_sha256"]:
            raise ValueError("Pinned wheel metadata changed.")
        receipt = wheel_receipt(read_json(index), relative_file(root, spec["wheel"]),
                                name, versions[name], collected, notices)
        receipt["index_sha256"] = spec["index_sha256"]
        receipts.append(receipt)
    return receipts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-dir", type=Path, required=True)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--package", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    # Import only in the CLI to avoid a cycle with the main artifact auditor.
    from .windows_release_notices import inside, relative_file
    root = Path(__file__).resolve().parents[2]
    audit_dir = inside(root, args.audit_dir.absolute())
    index_path = inside(root, args.index.absolute())
    wheel = inside(root, args.wheel.absolute())
    output = args.output.absolute()
    if not output.is_relative_to(root / "pilot-data") or ".." in output.parts:
        parser.error("Write evidence only to a new file below project pilot-data.")
    inside(root, output.parent)
    if output.exists():
        parser.error("Preserve earlier evidence; output already exists.")
    report = read_json(relative_file(audit_dir, "inventory.json"))
    archive = relative_file(audit_dir, "notice-texts.zip")
    if file_sha256(archive) != report["archive_sha256"]:
        raise ValueError("Audit notice archive changed.")
    package = next(row for row in report["python_packages"] if package_key(row["name"]) == args.package)
    if package["version"] != args.version:
        raise ValueError("Audit package version differs.")
    notices = {}
    with ZipFile(archive) as bundle:
        for item in package["notice_files"]:
            safe_member(item["path"])
            digest = digest_member(bundle, item["path"])
            if digest != {key: item[key] for key in ("bytes", "sha256")}:
                raise ValueError("Audit notice differs from recorded hash.")
            notices[item["path"]] = bundle.read(item["path"])
    receipt = wheel_receipt(read_json(index_path), wheel, args.package, args.version,
                            report["collected_files"], notices)
    receipt["index_sha256"] = file_sha256(index_path)
    output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"package": args.package, "native_files_matched": len(receipt["native_files"]),
                      "notices_matched": len(receipt["notice_files"]), "redistribution_status": "needs_review"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

