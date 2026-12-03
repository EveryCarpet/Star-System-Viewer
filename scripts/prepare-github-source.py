"""Create a reviewable, history-free SSV source snapshot; never publish or invoke Git."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "docs/release/source-export-files.json"
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
FORBIDDEN_PARTS = {".git", "pilot-data", "node_modules", ".venv", "venv", "dist",
                   "build", "__pycache__", ".pytest_cache", "source"}
FORBIDDEN_SUFFIXES = {".bsp", ".sqlite", ".sqlite3", ".db", ".log", ".pyc", ".pyd", ".dll",
                      ".exe", ".pem", ".key", ".pfx", ".p12", ".zip", ".tif", ".tiff"}
EXAMPLES = {"deploy.env.example", "frontend/.env.example"}
PRIVATE_DOCUMENTS = {"docs/release/provider-permission-drafts.md", "docs/handoff-2026-09-11.md",
                     "docs/product-decisions.md", "docs/release/open-source-alpha-plan.md"}
PATTERNS = {
    "private-key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "github-token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b"),
    "aws-access-key": re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "openai-key": re.compile(r"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{40,}\b"),
    "credential-url": re.compile(r"https?://[^\s/:@]+:[^\s/@]+@"),
    "personal-windows-path": re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+(?!Public[\\/]|Default[\\/])[^\\/\s]+[\\/]", re.I),
}


def local_path(path: Path) -> Path:
    if any(part.lower().startswith("onedrive") for part in path.parts):
        raise ValueError("Cloud-storage paths are outside this export boundary.")
    resolved = path.resolve()
    if any(part.lower().startswith("onedrive") for part in resolved.parts):
        raise ValueError("Cloud-storage paths are outside this export boundary.")
    return resolved


def source_path(root: Path, name: str) -> Path:
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError("Export entries must be relative POSIX file paths.")
    parts = name.split("/")
    if (PurePosixPath(name).is_absolute() or any(p in {"", ".", ".."} for p in parts)
            or any(p.endswith((".", " ")) for p in parts)
            or any(p.lower() in FORBIDDEN_PARTS for p in parts)
            or any(p.lower().startswith("onedrive") for p in parts)):
        raise ValueError("Forbidden source export path.")
    lower = name.lower()
    if lower in PRIVATE_DOCUMENTS:
        raise ValueError("Internal drafts and owner planning are not public source inputs.")
    if (Path(name).suffix.lower() in FORBIDDEN_SUFFIXES or any(s in lower for s in (".sqlite3-", ".sqlite-", ".db-"))
            or (any(p.lower().startswith(".env") for p in parts) and name not in EXAMPLES)):
        raise ValueError("Private, binary or generated file cannot enter source export.")
    current = root
    for part in parts:
        current /= part
        info = current.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Linked/reparse source export input is not allowed.")
    if not current.is_file() or not current.resolve().is_relative_to(root):
        raise ValueError("Source export input must be an ordinary in-project file.")
    return current


def category(name: str) -> str:
    if name.startswith("third_party/"):
        return "upstream_notices_and_provenance"
    if name.startswith(("public/assets/moon/", "public/assets/data/", "backend/tests/fixtures/")):
        return "scientific_data_separate_terms"
    return "project_source_may_contain_attributed_scientific_material"


def verify_scientific_index(records: dict, contents: dict) -> dict | None:
    """Bind reviewed science to the already-vetted export bytes, without new reads."""
    physical = {name for name in records
                if name.startswith(("public/assets/moon/", "public/assets/data/"))
                and not name.endswith(".gitkeep")}
    index = "docs/release/scientific-assets.json"
    if index not in contents:
        if physical:
            raise ValueError("Scientific assets require the reviewed scientific index.")
        return None
    try:
        policy = json.loads(contents[index].decode("utf-8-sig"))
        if (policy["schema_version"] != 1 or policy["release_authorized"] is not False
                or not isinstance(policy["groups"], list) or not policy["groups"]):
            raise ValueError("Invalid scientific review; it cannot authorize publication.")
        reviewed = set()
        for group in policy["groups"]:
            if not isinstance(group["files"], list) or not group["files"]:
                raise ValueError("Scientific review needs explicit files.")
            for item in group["files"]:
                name = item["path"]
                if name in reviewed or name not in records:
                    raise ValueError("Duplicate or unexported scientific review input.")
                if any(item[key] != records[name][key] for key in ("bytes", "sha256")):
                    raise ValueError("Scientific input changed; review again: " + name)
                reviewed.add(name)
        if not physical <= reviewed:
            raise ValueError("Unreviewed scientific asset in source export.")
        findings = policy["open_findings"]
        if not isinstance(findings, list) or any(
                not isinstance(item["id"], str) or not item["id"] for item in findings):
            raise ValueError("Invalid scientific review findings.")
        return {"reviewed_files": len(reviewed), "physical_assets": len(physical),
                "release_authorized": False, "open_findings": [item["id"] for item in findings]}
    except (KeyError, TypeError, UnicodeError) as exc:
        raise ValueError("Malformed scientific review index.") from exc


def prepare(output: Path, *, root: Path = ROOT) -> dict:
    root, output = local_path(root), local_path(output)
    if not output.is_relative_to(root / "pilot-data/github-source") or output == root / "pilot-data/github-source":
        raise ValueError("Choose a NEW directory under pilot-data/github-source.")
    if output.exists():
        raise FileExistsError("Refusing to overwrite an existing review snapshot.")
    manifest_path = source_path(root, MANIFEST)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    names = manifest.get("files")
    if (manifest.get("schema_version") != 1 or not isinstance(names, list) or not names
            or not all(isinstance(n, str) for n in names)
            or names != sorted(names) or len({n.casefold() for n in names}) != len(names)):
        raise ValueError("Manifest needs a sorted, case-insensitively unique explicit file list.")
    exceptions = manifest.get("fixture_exceptions", [])
    if not isinstance(exceptions, list) or any(
        not isinstance(item, dict) or item.get("path") not in names
        or not item["path"].startswith("backend/tests/") or item.get("rule") not in PATTERNS
        or not re.fullmatch(r"[0-9a-f]{64}", item.get("line_sha256", ""))
        or not isinstance(item.get("reason"), str) or not item["reason"].strip()
        for item in exceptions
    ):
        raise ValueError("Invalid exact-line reviewed test-fixture exception.")
    used_exceptions = set()
    contents, records, findings = {}, {}, []
    total = 0
    for name in names:
        path = source_path(root, name)
        if path.stat().st_size > MAX_FILE_BYTES:
            raise ValueError("Source export file exceeds its size budget: " + name)
        data = path.read_bytes()
        total += len(data)
        if len(data) > MAX_FILE_BYTES or total > MAX_TOTAL_BYTES:
            raise ValueError("Source export exceeds its size budget.")
        if name == "public/assets/moon/textures/moon_color_8k.webp":
            if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
                raise ValueError("Unexpected Moon texture format.")
        else:
            text = data.decode("utf-8-sig")
            for rule, pattern in PATTERNS.items():
                for match in pattern.finditer(text):
                    # Report location/rule, NEVER the matched secret or private text.
                    line_number = text.count("\n", 0, match.start()) + 1
                    line_hash = hashlib.sha256(text.splitlines()[line_number - 1].encode()).hexdigest()
                    reviewed = [i for i, item in enumerate(exceptions)
                                if (item["path"], item["rule"], item["line_sha256"]) == (name, rule, line_hash)]
                    if len(reviewed) == 1 and reviewed[0] not in used_exceptions:
                        used_exceptions.add(reviewed[0])
                    else:
                        findings.append({"path": name, "line": line_number, "rule": rule})
        contents[name] = data
        records[name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "category": category(name)}
    if findings:
        raise ValueError("Source review findings (values withheld): " + json.dumps(findings))
    if len(used_exceptions) != len(exceptions):
        raise ValueError("Stale or duplicate test-fixture scan exception; review the manifest.")
    science = verify_scientific_index(records, contents)
    report = {
        "schema_version": 1, "status": "source_snapshot_for_review_not_publication_approval",
        "file_count": len(records), "source_bytes": total, "files": records,
        "history_included": False, "published": False,
        "reviewed_test_fixture_findings": len(used_exceptions),
        "scan": "Bounded pattern checks, not a complete secret or rights audit.",
        "excluded": ["parent/sibling files", "Git history", "private profiles and drafts", "databases",
                     "kernels/raw inputs", "environments", "dependency binaries", "generated builds/logs"],
        "remaining": ["scientific-data/third-party scope review", "Windows artifact notices and acceptance",
                      "owner approval of exact GitHub destination and contents"],
    }
    if science is not None:
        report["scientific_input_review"] = science
    output.mkdir(parents=True, exist_ok=False)
    tree = output / "Star-System-Viewer"
    for name, data in contents.items():
        target = tree / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as handle:
            handle.write(data)
    archive = output / "Star-System-Viewer-source.zip"
    with ZipFile(archive, "x", compression=ZIP_DEFLATED, compresslevel=9) as bundle:
        for name, data in contents.items():
            entry = ZipInfo("Star-System-Viewer/" + name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | 0o644) << 16
            entry.compress_type = ZIP_DEFLATED
            bundle.writestr(entry, data, compresslevel=9)
    report["archive_sha256"] = hashlib.sha256(archive.read_bytes()).hexdigest()
    report["archive_bytes"] = archive.stat().st_size
    with (output / "source-review.json").open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = prepare(args.output)
    print(json.dumps({key: value for key, value in result.items() if key != "files"}, indent=2))
