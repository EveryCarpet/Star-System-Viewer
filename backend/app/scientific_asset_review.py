"""Offline, read-only evidence checks for the explicitly reviewed scientific inputs."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import stat
import struct
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
POLICY = "docs/release/scientific-assets.json"
SOURCE_LIST = "docs/release/source-export-files.json"
MAX_RECORDS = 20000
MAX_MEMBER_BYTES = 32 * 1024 * 1024


def local_path(root: Path, name: str, *, missing: bool = False) -> Path:
    parts = name.split("/")
    if (not name or "\\" in name or ":" in name or PurePosixPath(name).is_absolute()
            or any(p in {"", ".", ".."} or p.lower().startswith("onedrive") for p in parts)):
        raise ValueError("Use an explicit project-relative path.")
    current = root
    for part in parts:
        current /= part
        try:
            info = current.lstat()
        except FileNotFoundError:
            if missing:
                continue
            raise
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Linked scientific-review input/output is not allowed.")
    return current


def identity(path: Path) -> dict:
    with path.open("rb") as source:
        return {"bytes": path.stat().st_size, "sha256": hashlib.file_digest(source, "sha256").hexdigest()}


def read_json(path: Path, limit: int = 16 * 1024 * 1024) -> dict:
    if not 0 < path.stat().st_size <= limit:
        raise ValueError("Scientific JSON exceeds its size budget.")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dbf_rows(data: bytes, encoding: str) -> tuple[list[dict | None], int]:
    if len(data) < 33:
        raise ValueError("Truncated DBF header.")
    count = struct.unpack_from("<I", data, 4)[0]
    header, length = struct.unpack_from("<HH", data, 8)
    if (not 0 < count <= MAX_RECORDS or header < 33 or (header - 33) % 32
            or header > len(data) or data[header - 1] != 13
            or header + count * length > len(data)):
        raise ValueError("Invalid DBF dimensions or record budget.")
    fields = []
    for offset in range(32, header - 1, 32):
        field = data[offset:offset + 32]
        name = field[:11].split(b"\0", 1)[0].decode("ascii")
        kind, size = chr(field[11]), field[16]
        if not name or kind not in {"C", "N", "F"} or not size or name in {f[0] for f in fields}:
            raise ValueError("Unsupported or duplicate DBF field.")
        fields.append((name, kind, size))
    if sum(f[2] for f in fields) + 1 != length:
        raise ValueError("DBF field lengths do not match its record size.")
    rows, invalid = [], 0
    for index in range(count):
        record = data[header + index * length:header + (index + 1) * length]
        if record[0] == 42:
            rows.append(None)  # Keep alignment with the SHP record, including deleted rows.
            continue
        if record[0] != 32:
            raise ValueError("Unexpected DBF deletion flag.")
        row, cursor = {}, 1
        for name, kind, size in fields:
            raw = record[cursor:cursor + size].strip()
            cursor += size
            try:
                value = raw.decode(encoding)
            except UnicodeDecodeError:
                invalid += 1
                value = raw.decode(encoding, errors="replace")
            if not value:
                row[name] = None
            elif kind in {"N", "F"}:
                number = float(value)
                if not math.isfinite(number):
                    raise ValueError("Non-finite DBF number.")
                row[name] = number
            else:
                row[name] = value
        rows.append(row)
    return rows, invalid


def shp_points(data: bytes) -> list[tuple[float, float] | None]:
    if (len(data) < 100 or struct.unpack_from(">I", data)[0] != 9994
            or struct.unpack_from(">I", data, 24)[0] * 2 != len(data)
            or struct.unpack_from("<II", data, 28) != (1000, 1)):
        raise ValueError("Expected a complete point SHP file.")
    result, cursor = [], 100
    while cursor < len(data):
        if cursor + 8 > len(data) or len(result) >= MAX_RECORDS:
            raise ValueError("Truncated or excessive SHP records.")
        number, words = struct.unpack_from(">II", data, cursor)
        cursor += 8
        size = words * 2
        if number != len(result) + 1 or size < 4 or cursor + size > len(data):
            raise ValueError("Invalid SHP record.")
        kind = struct.unpack_from("<I", data, cursor)[0]
        if kind == 0 and size == 4:
            result.append(None)
        elif kind == 1 and size == 20:
            point = struct.unpack_from("<dd", data, cursor + 4)
            if not all(math.isfinite(v) for v in point):
                raise ValueError("Non-finite SHP point.")
            result.append(point)
        else:
            raise ValueError("Unsupported SHP record type.")
        cursor += size
    return result


def feature(row: dict, point: tuple[float, float]) -> dict:
    lon = row.get("center_lon") if row.get("center_lon") is not None else point[0]
    lat = row.get("center_lat") if row.get("center_lat") is not None else point[1]
    if not 0 <= lon <= 360 or not -90 <= lat <= 90:
        raise ValueError("Invalid lunar center longitude/latitude.")
    names = {"name": "name", "clean_name": "clean_name", "type": "type", "code": "code",
             "diameter_km": "diameter", "approval_status": "approval", "approval_date": "approvaldt",
             "origin": "origin", "quad_name": "quad_name", "quad_code": "quad_code", "link": "link"}
    properties = {key: row.get(source) for key, source in names.items()}
    properties.update(lat_planetocentric=lat, lon_east=lon,
                      source_authority="USGS/IAU Gazetteer of Planetary Nomenclature",
                      raw={key: value for key, value in row.items() if value is not None and value != ""})
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": properties}


def lunar_evidence(archive_path: Path, labels_path: Path) -> dict:
    with ZipFile(archive_path) as archive:
        entries = archive.infolist()
        if (len(entries) > 32 or len({i.filename.casefold() for i in entries}) != len(entries)
                or sum(i.file_size for i in entries) > 64 * 1024 * 1024):
            raise ValueError("Unexpected or oversized lunar source archive.")
        for item in entries:
            path = PurePosixPath(item.filename)
            if (path.is_absolute() or "\\" in item.filename or ":" in item.filename
                    or any(p in {"", ".", ".."} for p in item.filename.split("/"))
                    or item.is_dir() or (item.external_attr >> 16) & 0o170000 == 0o120000
                    or not 0 < item.file_size <= MAX_MEMBER_BYTES):
                raise ValueError("Unsafe lunar archive member.")
        members = {}
        for suffix in (".shp", ".dbf", ".cpg"):
            selected = [i for i in entries if i.filename.lower().endswith(suffix)]
            if len(selected) != 1:
                raise ValueError("Expected exactly one lunar SHP/DBF/CPG set.")
            members[suffix] = selected[0]
        if len({PurePosixPath(i.filename).with_suffix("") for i in members.values()}) != 1:
            raise ValueError("Lunar SHP/DBF/CPG names do not match.")
        cpg = archive.read(members[".cpg"]).decode("ascii").strip().upper()
        if cpg not in {"UTF-8", "UTF8"}:
            raise ValueError("This review expects the source-declared UTF-8 encoding.")
        dbf = archive.read(members[".dbf"])
        points = shp_points(archive.read(members[".shp"]))
    old_rows, _ = dbf_rows(dbf, "latin1")
    utf_rows, invalid = dbf_rows(dbf, "utf-8")
    if len(points) != len(old_rows):
        raise ValueError("SHP/DBF record counts differ; do not truncate or shift rows.")
    old, corrected = [], []
    for legacy, utf, point in zip(old_rows, utf_rows, points):
        if legacy is not None and point is not None and legacy.get("name"):
            old.append(feature(legacy, point))
            corrected.append(feature(utf, point))
    actual = read_json(labels_path)
    legacy_matches = actual.get("features") == old
    utf8_matches = actual.get("features") == corrected and invalid == 0
    if actual.get("type") != "FeatureCollection" or not (legacy_matches or utf8_matches):
        raise ValueError("Runtime lunar records match neither the legacy conversion nor source-declared UTF-8.")
    if any(before["geometry"] != after["geometry"] for before, after in zip(old, corrected)):
        raise ValueError("Text decoding changed geometry unexpectedly.")
    changed, fields, names = 0, Counter(), []
    for before, after in zip(old, corrected):
        if before != after:
            changed += 1
        for key in before["properties"]:
            if before["properties"][key] != after["properties"][key]:
                fields[key] += 1
        if before["properties"]["name"] != after["properties"]["name"]:
            names.append(before["properties"]["link"])
    return {"source_records": len(points), "runtime_features": len(old),
            "legacy_semantic_reproduction_verified": legacy_matches, "byte_reproduction_claimed": False,
            "utf8_semantic_reproduction_verified": utf8_matches,
            "runtime_source_encoding": "UTF-8" if utf8_matches else "legacy-latin1",
            "remaining_affected_names": 0 if utf8_matches else len(names),
            "declared_encoding": cpg, "legacy_decoder": "latin1",
            "utf8_affected_features": changed, "utf8_affected_fields": dict(fields),
            "utf8_affected_names": len(names), "example_name_feature_links": names[:8],
            "source_invalid_utf8_fields": invalid, "geometry_unchanged_by_decoding": True,
            "retrieved_at_utc": None, "runtime_rewritten": False}


def review(root: Path, *, package_relative: str | None = None, with_local_sources: bool = False) -> dict:
    root = root.resolve(strict=True)
    policy = read_json(local_path(root, POLICY))
    if policy.get("schema_version") != 1 or policy.get("release_authorized") is not False:
        raise ValueError("Unsupported scientific review; this tool cannot approve release.")
    source_files = set(read_json(local_path(root, SOURCE_LIST))["files"])
    declared = {}
    for group in policy["groups"]:
        for item in group["files"]:
            name = item["path"]
            if name in declared or name not in source_files:
                raise ValueError("Duplicate or unexported scientific input.")
            if identity(local_path(root, name)) != {key: item[key] for key in ("bytes", "sha256")}:
                raise ValueError("Scientific input changed; review again: " + name)
            declared[name] = item
    # New physical scientific assets in the export list require explicit source review.
    physical = {p for p in source_files if p.startswith(("public/assets/data/", "public/assets/moon/"))
                and not p.endswith(".gitkeep")}
    if not physical <= declared.keys():
        raise ValueError("Unreviewed scientific asset in source export.")
    packaged = []
    if package_relative is not None:
        package = local_path(root, package_relative)
        for name in sorted(physical):
            item = declared[name]
            if identity(local_path(package, "_internal/" + name)) != {key: item[key] for key in ("bytes", "sha256")}:
                raise ValueError("Packaged scientific asset differs from reviewed source: " + name)
            packaged.append(name)
    local = {"status": "not_requested; raw sources intentionally excluded from source distribution"}
    if with_local_sources:
        for item in policy["local_sources"]:
            if identity(local_path(root, item["path"])) != {key: item[key] for key in ("bytes", "sha256")}:
                raise ValueError("Local raw source differs from reviewed bytes.")
        local = {"status": "local_source_identities_verified",
                 "lunar_labels": lunar_evidence(local_path(root, policy["lunar_source_zip"]),
                                                local_path(root, policy["lunar_runtime_labels"])),
                 "texture": "Raw/runtime identities only; no decoder installed, no pixel conversion/reproduction claimed."}
    return {"schema_version": 1, "status": "scientific_evidence_checked_open_findings",
            "release_authorized": False, "review_date": policy["review_date"],
            "reviewed_files": len(declared), "groups": policy["groups"],
            "packaged_physical_assets_verified": packaged, "local_evidence": local,
            "open_findings": policy["open_findings"], "source_policy_checks": policy["source_policy_checks"],
            "scope": "Exact listed source identities and optional physical package assets. Not compiled-code verification, legal clearance, accuracy certification or a new dataset retrieval."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", help="Optional project-relative Windows package folder.")
    parser.add_argument("--with-local-sources", action="store_true", help="Verify existing raw files; never download them.")
    parser.add_argument("--output", required=True, help="New project-relative pilot-data/release-review folder.")
    args = parser.parse_args()
    if not args.output.startswith("pilot-data/release-review/"):
        parser.error("Use a new project-local review folder.")
    output = local_path(ROOT, args.output, missing=True)
    if output.exists():
        parser.error("Preserve prior evidence; output already exists.")
    result = review(ROOT, package_relative=args.package, with_local_sources=args.with_local_sources)
    output.mkdir(parents=True, exist_ok=False)
    (output / "review.json").write_text(json.dumps(result, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("status", "reviewed_files", "packaged_physical_assets_verified", "local_evidence", "open_findings")}, indent=2))
    return 2  # Evidence recorded; documented source/data-quality findings remain open.


if __name__ == "__main__":
    raise SystemExit(main())
