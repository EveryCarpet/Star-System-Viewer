"""Read-only audit of a trusted local PyInstaller build; never run the executable.

This is build tooling, not an endpoint or a scanner for untrusted downloaded EXEs.
It binds Python ownership/notices to the actual embedded module table and records
native files separately. It does not certify legal clearance or binary safety.
"""
from __future__ import annotations

import argparse
import ast
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import sys
from types import CodeType
from zipfile import ZipFile

from .release_checks import file_sha256
from .release_notices import Inventory, MAX_FILE_BYTES, MAX_TOTAL_BYTES, write_inventory
from .windows_runtime_review import runtime_record, runtime_review
from .windows_native_sources import bind_receipts, reviewed_receipts, receipts_from_inputs

NAME = "Star-System-Viewer"
MAX_TOC_BYTES = 4 * 1024 * 1024
MAX_ROWS = 10000


def key(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def inside(root: Path, path: Path) -> Path:
    # Check lexical containment first: never follow a manifest path outside SSV.
    if ".." in path.parts or not path.is_absolute() or not path.is_relative_to(root):
        raise ValueError("Audit path must stay inside the project.")
    resolved = path.resolve(strict=True)
    if path.is_symlink() or not resolved.is_relative_to(root):
        raise ValueError("Linked or escaping audit input.")
    return resolved


def relative_file(root: Path, name: str) -> Path:
    name = name.replace("\\", "/")
    logical = PurePosixPath(name)
    if (not name or logical.is_absolute() or PureWindowsPath(name).drive
            or ".." in logical.parts or ":" in name):
        raise ValueError("Unsafe manifest path.")
    return inside(root, root.joinpath(*logical.parts))


def native_members(folder: Path) -> set[str]:
    pending, result, seen = [folder], set(), 0
    while pending:
        for path in pending.pop().iterdir():
            seen += 1
            if seen > MAX_ROWS:
                raise ValueError("Bundle file budget exceeded.")
            if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
                raise ValueError("Linked bundle input.")
            if path.is_dir():
                pending.append(path)
            elif path.suffix.lower() in {".exe", ".dll", ".pyd"}:
                result.add(path.relative_to(folder).as_posix().casefold())
    return result


def read_rows(work: Path, filename: str, slot: int) -> list:
    path = relative_file(work, filename)
    if path.stat().st_size > MAX_TOC_BYTES:
        raise ValueError("Build manifest exceeds audit budget.")
    data = ast.literal_eval(path.read_text("utf-8"))
    if not isinstance(data, tuple) or len(data) != slot + 1 or not isinstance(data[slot], list):
        raise ValueError("Unexpected build manifest schema.")
    rows = data[slot]
    if len(rows) > MAX_ROWS or any(
        not isinstance(row, tuple) or len(row) != 3
        or not isinstance(row[0], str) or not isinstance(row[1], (str, type(None)))
        or not isinstance(row[2], str) for row in rows
    ):
        raise ValueError("Invalid build manifest rows.")
    if len({row[0].casefold() for row in rows}) != len(rows):
        raise ValueError("Duplicate manifest destination.")
    return rows


def normalized_code(code: CodeType) -> CodeType:
    # PyInstaller strips source paths. Ignore that field only, not bytecode,
    # constants, line tables, exception tables or compiler optimization.
    return code.replace(co_filename="", co_consts=tuple(
        normalized_code(value) if isinstance(value, CodeType) else value
        for value in code.co_consts
    ))


def archive_reader(executable: Path):
    # Optional existing build dependency, imported only for this offline audit.
    from PyInstaller.archive.readers import CArchiveReader
    archive = CArchiveReader(str(executable))
    return archive.open_embedded_archive("PYZ.pyz"), sorted(archive.toc)


def distribution_index(site: Path, distributions) -> tuple[dict, dict]:
    owners, packages = {}, {}
    for distribution in distributions:
        name = key(distribution.metadata["Name"])
        if name in packages:
            raise ValueError("Duplicate installed distribution.")
        packages[name] = distribution
        for file in distribution.files or []:
            path = Path(distribution.locate_file(file))
            if ".." in path.parts or not path.is_relative_to(site):
                continue
            identity = str(path).casefold()
            if identity in owners and owners[identity] != name:
                raise ValueError("Ambiguous installed-file ownership.")
            owners[identity] = name
    return owners, packages


def preserved_notices(folder: Path) -> tuple[dict, dict[str, bytes]]:
    evidence = inside(folder, folder / "build-environment-notices")
    report = json.loads(relative_file(evidence, "inventory.json").read_text("utf-8"))
    archive = relative_file(evidence, "notice-texts.zip")
    if file_sha256(archive) != report["archive_sha256"]:
        raise ValueError("Build-environment notice archive changed.")
    files = {}
    records = [report["python_runtime_notice"]]
    records += [item for package in report["python_packages"] for item in package["notice_files"]]
    with ZipFile(archive) as bundle:
        if len(records) > 5000 or sum(item["bytes"] for item in records if item) > MAX_TOTAL_BYTES:
            raise ValueError("Notice budget exceeded.")
        for item in records:
            if item is None:
                raise ValueError("Recorded runtime notice is missing.")
            path = item["path"]
            if PurePosixPath(path).is_absolute() or ".." in PurePosixPath(path).parts or "\\" in path or ":" in path:
                raise ValueError("Unsafe archived notice name.")
            info = bundle.getinfo(path)
            if info.file_size != item["bytes"] or not 0 < info.file_size <= MAX_FILE_BYTES:
                raise ValueError("Recorded notice size mismatch.")
            raw = bundle.read(info)
            if hashlib.sha256(raw).hexdigest() != item["sha256"] or path in files:
                raise ValueError("Recorded notice hash mismatch or duplicate.")
            files[path] = raw
    return report, files


def proxy_supplement(root: Path, site: Path, version: str) -> tuple[dict, dict[str, bytes]]:
    directory = inside(root, root / "third_party/proxy_tools/0.1.0")
    provenance_path = relative_file(directory, "provenance.json")
    provenance = json.loads(provenance_path.read_text("utf-8"))
    if provenance["distribution"] != "proxy_tools" or version != provenance["version"]:
        raise ValueError("proxy_tools notice requires a new version review.")
    source = relative_file(site, provenance["source_file"])
    notice = relative_file(directory, "LICENSE.txt")
    if file_sha256(source) != provenance["source_sha256"] or file_sha256(notice) != provenance["notice_sha256"]:
        raise ValueError("proxy_tools source/notice differs from reviewed bytes.")
    prefix = "supplemental/proxy_tools/0.1.0/"
    return provenance, {
        prefix + "LICENSE.txt": notice.read_bytes(),
        prefix + "provenance.json": provenance_path.read_bytes(),
    }


def webview2_supplement(root: Path, folder: Path) -> tuple[dict, dict[str, bytes]]:
    directory = inside(root, root / "third_party/microsoft-webview2/1.0.3856.49")
    provenance_path = relative_file(directory, "provenance.json")
    provenance = json.loads(provenance_path.read_text("utf-8"))
    if provenance["component"] != "Microsoft.Web.WebView2" or provenance["version"] != "1.0.3856.49":
        raise ValueError("WebView2 SDK requires a new version review.")
    expected = {item["path"].casefold() for item in provenance["bundled_files"]}
    actual = {name for name in native_members(folder)
              if PurePosixPath(name).name.startswith("microsoft.web.webview2.")
              or PurePosixPath(name).name == "webview2loader.dll"}
    if actual != expected or len(expected) != 5:
        raise ValueError("WebView2 SDK file set differs from reviewed files.")
    for item in provenance["bundled_files"]:
        path = relative_file(folder, item["path"])
        if path.stat().st_size != item["bytes"] or file_sha256(path) != item["sha256"]:
            raise ValueError("WebView2 SDK binary differs from reviewed official archive.")
    prefix = "supplemental/microsoft-webview2/1.0.3856.49/"
    files = {prefix + "provenance.json": provenance_path.read_bytes()}
    if {item["path"] for item in provenance["notice_files"]} != {"LICENSE.txt", "NOTICE.txt"}:
        raise ValueError("Incomplete WebView2 SDK notices.")
    for item in provenance["notice_files"]:
        path = relative_file(directory, item["path"])
        if path.stat().st_size != item["bytes"] or file_sha256(path) != item["sha256"]:
            raise ValueError("WebView2 SDK notice differs from reviewed original.")
        files[prefix + item["path"]] = path.read_bytes()
    return provenance, files


def audit_bundle(root: Path, folder: Path, work: Path, *, distributions=None, reader=None,
                 runtime_metadata_reader=None, native_source_receipts=None) -> tuple[dict, dict]:
    root = root.resolve(strict=True)
    folder, work = inside(root, folder), inside(root, work)
    executable = relative_file(folder, f"{NAME}.exe")
    pyz_rows = read_rows(work, "PYZ-00.toc", 1)
    collect_rows = read_rows(work, "COLLECT-00.toc", 0)
    frozen, bootstrap = (reader or archive_reader)(executable)
    if set(frozen.toc) != {row[0] for row in pyz_rows}:
        raise ValueError("Executable module table differs from build manifest.")
    environment, original_notices = preserved_notices(folder)
    build_inputs = environment.get("build_inputs", {})
    site = relative_file(root, build_inputs.get("site_packages", "backend/.venv/Lib/site-packages"))
    upstream_runtime = None
    if build_inputs.get("runtime"):
        from .windows_release_runtime import verified_context, verify_source
        upstream_runtime = verified_context(root, build_inputs["runtime"])
        if upstream_runtime[1]["version"] != build_inputs["python_version"]:
            raise ValueError("Recorded build/runtime versions differ.")
    recorded_packages = {key(item["name"]): item for item in environment["python_packages"]}
    owners, installed = distribution_index(site, distributions if distributions is not None
                                           else metadata.distributions(path=[str(site)]))
    modules, collected, issues, microsoft_runtimes = [], [], [], []
    counts = defaultdict(lambda: {"modules": 0, "native_files": 0, "data_files": 0})
    runtime_source = next((Path(source).parent for name, source, kind in collect_rows
                           if re.fullmatch(r"python\d{2,3}\.dll", name, re.I) and source), None)
    if upstream_runtime and runtime_source != upstream_runtime[0]:
        raise ValueError("Collected interpreter differs from the reviewed runtime directory.")
    verified_runtime_modules = 0

    def ownership(source: str | None) -> tuple[str, Path | None]:
        if source is None:
            return "namespace", None
        path = Path(source)
        if path.is_relative_to(site):
            inside(root, path)
            owner = owners.get(str(path).casefold())
            if not owner:
                raise ValueError("Unowned installed source in build manifest.")
            record = recorded_packages.get(owner)
            if not record or record["version"] != installed[owner].version:
                raise ValueError("Installed version differs from recorded build environment.")
            return owner, path
        if runtime_source and path.is_relative_to(runtime_source):
            if upstream_runtime:
                verify_source(upstream_runtime[0], path, upstream_runtime[1])
                return "python-runtime-recorded", path
            # Historical builds record external runtime paths without reading them.
            return "python-runtime-recorded", None
        if path.is_relative_to(root):
            inside(root, path)
            return "ssv-or-generated", path
        return "unmapped-external", None

    for name, source, kind in pyz_rows:
        if kind not in {"PYMODULE", "PYMODULE-1", "PYMODULE-2"}:
            raise ValueError("Unsupported compiled-module type.")
        # PyInstaller records namespace packages as '-' with PYZ type 3.
        # They have no source/bytecode; never mistake this sentinel for a path.
        if frozen.toc[name][0] == 3:
            if source not in {None, "-"} or frozen.toc[name][2] != 0:
                raise ValueError("Namespace metadata differs from frozen archive.")
            modules.append({"module": name, "owner": "namespace",
                            "compiled_source_verified": False})
            continue
        if source in {None, "-"}:
            raise ValueError("Executable module is missing its source record.")
        owner, path = ownership(source)
        verified = False
        if owner in installed or (owner == "python-runtime-recorded" and upstream_runtime):
            optimization = int(kind[-1]) if kind[-1].isdigit() else 0
            code = compile(path.read_bytes(), name, "exec", dont_inherit=True, optimize=optimization)
            if normalized_code(code) != normalized_code(frozen.extract(name)):
                raise ValueError("Frozen Python module differs from installed source: " + name)
            if owner in installed:
                counts[owner]["modules"] += 1
            else:
                verified_runtime_modules += 1
            verified = True
        elif owner == "unmapped-external":
            issues.append({"scope": name, "reason": "External source ownership not mapped."})
        modules.append({"module": name, "owner": owner, "compiled_source_verified": verified})

    native_paths = set()
    for destination, source, kind in collect_rows:
        if kind not in {"EXECUTABLE", "BINARY", "EXTENSION", "DATA"}:
            raise ValueError("Unsupported collected-file type.")
        relative = destination.replace("\\", "/")
        if kind != "EXECUTABLE":
            relative = "_internal/" + relative
        path = relative_file(folder, relative)
        owner, source_path = ownership(source)
        digest = file_sha256(path)
        source_verified = False
        if owner in installed:
            if digest != file_sha256(source_path):
                raise ValueError("Bundled dependency file differs from source: " + relative)
            source_verified = True
            counts[owner]["native_files" if kind in {"BINARY", "EXTENSION"} else "data_files"] += 1
        runtime_verified = bool(upstream_runtime and owner == "python-runtime-recorded")
        if runtime_verified and digest != file_sha256(source_path):
            raise ValueError("Bundled runtime bytes differ from upstream source: " + relative)
        native = path.suffix.lower() in {".exe", ".dll", ".pyd"}
        if native:
            native_paths.add(relative.casefold())
        collected.append({"path": relative, "kind": kind, "owner": owner,
                          "bytes": path.stat().st_size, "sha256": digest,
                          "installed_source_verified": source_verified, "native": native,
                          "runtime_source_verified": runtime_verified})
        runtime = runtime_record(collected[-1], source, path, metadata_reader=runtime_metadata_reader)
        if runtime is not None:
            microsoft_runtimes.append(runtime)
    actual_native = native_members(folder)
    if actual_native != native_paths:
        raise ValueError("Native file set differs from build manifest.")

    selected = set(counts)
    # The bootloader and embedded bootstrap modules are build-tool contributions,
    # even when PyInstaller itself is not a normal frozen application import.
    notice_owners = selected | {"pyinstaller"}
    chosen_notices = {
        path: raw for path, raw in original_notices.items()
        if path.startswith("runtime/python/") or any(path.startswith("python/" + name + "/") for name in notice_owners)
    }
    supplement = None
    if "proxy-tools" in selected:
        supplement, extra = proxy_supplement(root, site, installed["proxy-tools"].version)
        chosen_notices.update(extra)
    webview2 = None
    if "pywebview" in selected:
        webview2, extra = webview2_supplement(root, folder)
        chosen_notices.update(extra)
    packages = []
    for name in sorted(selected):
        record = recorded_packages[name]
        if not record["notice_files"] and not (name == "proxy-tools" and supplement):
            issues.append({"scope": name, "reason": "No original notice text preserved."})
        packages.append({**record, **counts[name], "supplemental_notice": name == "proxy-tools" and bool(supplement)})
    issues.extend(item for item in environment.get("issues", [])
                  if key(item["scope"]) in notice_owners
                  and not (key(item["scope"]) == "proxy-tools" and supplement
                           and item["reason"].startswith("No shipped notice files")))
    runtime_report = runtime_review(microsoft_runtimes)
    if native_source_receipts is None:
        native_source_receipts = (receipts_from_inputs(root, build_inputs["wheel_evidence"],
                                 collected, packages, chosen_notices)
                                 if build_inputs.get("wheel_evidence") else reviewed_receipts(root))
    wheel_sources = bind_receipts(native_source_receipts, collected, packages, chosen_notices)
    if microsoft_runtimes:
        bind_runtime_provenance(runtime_report, collected, wheel_sources)
        verified = runtime_report["upstream_archive_matches"] == len(microsoft_runtimes)
        issues.append({
            "scope": "microsoft-runtime",
            "reason": ("VC runtime bytes match verified Python/NumPy upstream archives; Microsoft redistribution conditions remain open."
                       if verified else "Some VC/UCRT files still lack upstream archive evidence; redistribution conditions remain open."),
        })
    if wheel_sources["runtime_specific_tls_inputs"]:
        issues.append({
            "scope": "development-python-runtime",
            "reason": "This build carries a runtime-specific TLS policy input; review the development Python distribution or use a separately verified release runtime. Do not remove or rewrite its trust policy.",
        })
    issues.append({
        "scope": "native-components",
        "reason": "Native wheel/notice matches are recorded in native_wheel_review, not treated as redistribution grants. Python runtime provenance, Microsoft component terms and final distribution obligations remain separate.",
    })
    report = {
        "schema_version": 1, "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "needs_review", "release_authorized": False,
        "scope": "Exact embedded module membership and collected file hashes; selected Python provenance and notice evidence, not full legal clearance",
        "executable_sha256": file_sha256(executable),
        "build_manifest_sha256": {name: file_sha256(work / name) for name in ("PYZ-00.toc", "COLLECT-00.toc")},
        "python_module_count": len(modules),
        "verified_dependency_module_count": sum(row["compiled_source_verified"] and row["owner"] in installed for row in modules),
        "namespace_count": sum(row["owner"] == "namespace" for row in modules),
        "collected_file_count": len(collected), "native_file_count": len(native_paths),
        "python_packages": packages, "bootstrap_entries": bootstrap,
        "environment_only_packages": sorted(set(recorded_packages) - selected - {"pyinstaller"}),
        "modules": modules, "collected_files": collected, "proxy_tools_supplement": supplement,
        "webview2_supplement": webview2,
        "microsoft_runtime_review": runtime_report,
        "native_wheel_review": wheel_sources,
        "upstream_python_runtime": ({
            "version": upstream_runtime[1]["version"],
            "archive_url": upstream_runtime[1]["archive_url"],
            "archive_sha256": upstream_runtime[1]["archive_sha256"],
            "verified_runtime_modules": verified_runtime_modules,
            "verified_native_files": sum(row["native"] and row["runtime_source_verified"] for row in collected),
            "release_authorized": False,
        } if upstream_runtime else None),
        "notice_file_count": len(chosen_notices), "issues": issues,
        "limitations": [
            "Never executes frozen modules; normalized comparison ignores only co_filename.",
            "External Python-runtime paths are classified from build records, not read or authenticated.",
            "SSV modules, standard library and bootloader need their separate version/provenance context.",
            "Native component sub-licenses may differ from the package that carries them.",
            "Browser WebView2 Runtime and .NET prerequisites are separate from bundled SDK/interop DLLs.",
            "Compiled metadata can include packages with zero code modules; counts distinguish this.",
            "No claim of reproducible build, exact licensing closure, vulnerability scan or publication approval.",
        ],
    }
    return report, chosen_notices


def bind_runtime_provenance(runtime_report: dict, collected: list[dict], wheel_review: dict) -> None:
    """Separate verified archive provenance from Microsoft redistribution permission."""
    collected_by_path = {row["path"].casefold(): row for row in collected}
    wheel_matches = {(row["path"].casefold(), row["sha256"])
                     for wheel in wheel_review.get("reviewed_wheels", [])
                     for row in wheel["native_files"]}
    matches = 0
    for row in runtime_report["files"]:
        actual = collected_by_path.get(row["path"].casefold(), {})
        same_file = actual.get("sha256") == row["sha256"]
        origin = "unverified"
        if same_file and actual.get("runtime_source_verified"):
            origin = "verified_python_archive"
        elif same_file and (row["path"].casefold(), row["sha256"]) in wheel_matches:
            origin = "verified_dependency_wheel"
        row["upstream_archive_provenance"] = origin
        if origin != "unverified":
            matches += 1
            row["reason"] = "Upstream distribution bytes are verified; this is not direct Microsoft authorization or completion of downstream terms."
        else:
            row["reason"] = "No matching upstream archive evidence; provenance and redistribution conditions remain open."
        # official_archive_match_verified remains false: a Python/NumPy archive
        # must not be relabeled a direct Microsoft redistributable archive.
    runtime_report["upstream_archive_matches"] = matches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    # Normalize CLI ../ segments lexically before containment checks, not by
    # following potentially external links. Build-manifest paths stay stricter.
    build = inside(root, Path(os.path.abspath(args.build)))
    output = Path(os.path.abspath(args.output))
    if not output.is_relative_to(root / "pilot-data") or ".." in output.parts:
        parser.error("Use a new output directory below project pilot-data.")
    inside(root, output.parent)
    if output.exists():
        parser.error("Output already exists; preserve earlier evidence.")
    report, files = audit_bundle(root, build / "dist" / NAME, build / "work" / NAME)
    write_inventory(output, report, files)
    summary = {field: report[field] for field in (
        "status", "python_module_count", "verified_dependency_module_count",
        "collected_file_count", "native_file_count", "notice_file_count", "issues"
    )}
    summary["pypi_matched_native_files"] = report["native_wheel_review"]["pypi_matched_native_files"]
    summary["runtime_specific_tls_status"] = report["native_wheel_review"]["runtime_specific_tls_status"]
    print(json.dumps(summary, indent=2))
    return 2  # Native/legal review remains open even when integrity checks pass.


if __name__ == "__main__":
    sys.exit(main())
