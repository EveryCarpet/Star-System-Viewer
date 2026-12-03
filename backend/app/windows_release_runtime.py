"""Prepare and audit an upstream Windows Python runtime without a system install."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from zipfile import ZipFile

from .release_checks import file_sha256

MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
MAX_EXPANDED_BYTES = 256 * 1024 * 1024
MAX_FILES = 5000


def load_provenance(root: Path, relative: str) -> tuple[Path, dict]:
    from .windows_release_notices import relative_file
    path = relative_file(root, relative)
    if path.stat().st_size > 2 * 1024 * 1024:
        raise ValueError("Runtime provenance exceeds its size limit.")
    record = json.loads(path.read_text("utf-8-sig"))
    if (record["schema_version"] != 1 or record["component"] != "CPython"
            or record["architecture"] != "x64" or len(record["files"]) != record["file_count"]
            or len({name.casefold() for name in record["files"]}) != record["file_count"]
            or record["file_count"] > MAX_FILES
            or record["expanded_bytes"] > MAX_EXPANDED_BYTES):
        raise ValueError("Unsupported runtime provenance.")
    for name, item in record["files"].items():
        logical = PurePosixPath(name)
        if (not name or "\\" in name or ":" in name or logical.is_absolute()
                or any(part in {"", ".", ".."} for part in name.split("/"))
                or not 0 <= item["bytes"] <= MAX_EXPANDED_BYTES
                or not re.fullmatch(r"[0-9a-f]{64}", item["sha256"])):
            raise ValueError("Unsafe runtime manifest entry.")
    return path, record


def prepare(root: Path, archive: Path, output: Path, provenance: str) -> dict:
    from .windows_release_notices import inside
    root = root.resolve(strict=True)
    archive = inside(root, archive)
    output = output.absolute()
    if ".." in output.parts or not output.is_relative_to(root / "pilot-data/release-env"):
        raise ValueError("Runtime output must be new and below pilot-data/release-env.")
    _, record = load_provenance(root, provenance)
    if (not 0 < archive.stat().st_size <= MAX_ARCHIVE_BYTES
            or archive.stat().st_size != record["archive_bytes"]
            or file_sha256(archive) != record["archive_sha256"]):
        raise ValueError("Runtime archive size/hash differs from reviewed upstream bytes.")
    with ZipFile(archive) as bundle:
        entries = [row for row in bundle.infolist()
                   if row.filename.startswith("tools/") and not row.is_dir()]
        names = [row.filename.removeprefix("tools/") for row in entries]
        if (len(names) != len(set(name.casefold() for name in names))
                or set(names) != set(record["files"])
                or sum(row.file_size for row in entries) != record["expanded_bytes"]
                or any((row.external_attr >> 16) & 0o170000 == 0o120000 or row.flag_bits & 1 for row in entries)):
            raise ValueError("Runtime archive membership differs from review.")
        output.parent.mkdir(parents=True, exist_ok=True)
        inside(root, output.parent)
        output.mkdir(exist_ok=False)
        for entry, name in zip(entries, names):
            target = output / "tools" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            expected = record["files"][name]
            if entry.file_size != expected["bytes"]:
                raise ValueError("Runtime archive member size changed.")
            sha, count = hashlib.sha256(), 0
            with bundle.open(entry) as source, target.open("xb") as destination:
                while chunk := source.read(1024 * 1024):
                    count += len(chunk)
                    if count > expected["bytes"]:
                        raise ValueError("Runtime member exceeds expected size.")
                    sha.update(chunk)
                    destination.write(chunk)
            if count != expected["bytes"] or sha.hexdigest() != expected["sha256"]:
                raise ValueError("Runtime member differs from reviewed bytes.")
    return {"runtime": (output / "tools").relative_to(root).as_posix(),
            "provenance": provenance, "files": len(entries), "system_install": False}


def runtime_context(root: Path, runtime: Path, provenance: str) -> dict:
    from .windows_release_notices import inside
    runtime = inside(root, runtime)
    path, record = load_provenance(root, provenance)
    # Verify a required identity member immediately. Every used source/member is
    # verified separately by the artifact audit before it can count as upstream.
    verify_source(runtime, runtime / "python.exe", record)
    return {"directory": runtime.relative_to(root).as_posix(),
            "provenance": path.relative_to(root).as_posix(),
            "provenance_sha256": file_sha256(path), "version": record["version"]}


def verified_context(root: Path, context: dict) -> tuple[Path, dict]:
    from .windows_release_notices import relative_file
    runtime = relative_file(root, context["directory"])
    path, record = load_provenance(root, context["provenance"])
    if file_sha256(path) != context["provenance_sha256"] or record["version"] != context["version"]:
        raise ValueError("Recorded runtime provenance changed.")
    return runtime, record


def verify_source(runtime: Path, path: Path, record: dict) -> None:
    from .windows_release_notices import relative_file
    if not path.is_relative_to(runtime):
        raise ValueError("Runtime source leaves the reviewed directory.")
    name = path.relative_to(runtime).as_posix()
    expected = next((item for key, item in record["files"].items()
                     if key.casefold() == name.casefold()), None)
    if expected is None:
        raise ValueError("Runtime source is not in the upstream archive: " + name)
    source = relative_file(runtime, name)
    if source.stat().st_size != expected["bytes"] or file_sha256(source) != expected["sha256"]:
        raise ValueError("Runtime source differs from upstream archive: " + name)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--provenance", default="third_party/python/3.14.10/provenance.json")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    print(json.dumps(prepare(root, args.archive.absolute(), args.output.absolute(), args.provenance), indent=2))


if __name__ == "__main__":
    main()

