"""Local Windows packaging, with an explicit asset graph and private-data exclusion."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from importlib import metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig

from .release_checks import check_release_assets, file_sha256
from .release_notices import Inventory, python_packages, write_inventory
from .release_licensing import copy_documents, read_documents, verify_documents
from .resource_paths import resource_root
from .windows_build_policy import (
    controlled_build_environment, runtime_tls_data, verify_controlled_native_sources, verify_runtime_tls_data,
)

NAME = "Star-System-Viewer"
BUILD_TOOLS = {"pyinstaller": "6.22.3", "pyinstaller-hooks-contrib": "2026.8"}
SKYFIELD_DATA = ("iers.npz", "delta_t.npz", "historic_deltat.npy",
                "morrison_stephenson_deltat.npy", "nutation.npz")
FORBIDDEN_SUFFIXES = {".sqlite3", ".db", ".bsp", ".tle", ".tif", ".tiff", ".exr", ".img", ".log"}
FORBIDDEN_PARTS = {".git", ".venv", "node_modules", "source", "pilot-data", "webview-profile"}


def asset_plan(root: Path) -> dict:
    # Reuse the same literal runtime graph that is checked in the Linux image.
    report = check_release_assets(root / "public" / "assets")
    for relative in report["assets"]:
        source = root / "public" / "assets" / relative
        if source.is_symlink():
            raise ValueError("Symlink is not a package input: " + relative)
    return report


def verify_bundle(folder: Path, assets: dict, legal_documents: dict[str, bytes]) -> dict:
    if not (folder / f"{NAME}.exe").is_file():
        raise ValueError("Packaged executable is missing.")
    verify_documents(folder, legal_documents)
    asset_root = folder / "_internal" / "public" / "assets"
    checked = check_release_assets(asset_root, strict_package=True)
    if checked["assets"] != assets:
        raise ValueError("Packaged assets differ from the validated inputs.")
    files = {}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink():
            raise ValueError("Symlink in executable package.")
        if not path.is_file():
            continue
        relative = path.relative_to(folder)
        if (path.suffix.lower() in FORBIDDEN_SUFFIXES
                or FORBIDDEN_PARTS.intersection(part.lower() for part in relative.parts)
                or path.name.lower().startswith(".env")
                or ".sqlite3-" in path.name.lower() or ".db-" in path.name.lower()
                or path.name in {"profile.json", "synthetic-saved-places.json"}):
            raise ValueError("Private/raw input in executable package: " + str(relative))
        files[relative.as_posix()] = {"bytes": path.stat().st_size, "sha256": file_sha256(path)}
    return {"files": files, "bytes": sum(item["bytes"] for item in files.values()),
            "file_count": len(files), "asset_count": checked["asset_count"]}


def collect_build_notices(output: Path, build_inputs: dict | None = None):
    # Evidence for the build environment, not a claim that every package is shipped.
    inventory = Inventory()
    distributions = [item for item in metadata.distributions()
                     if item.metadata.get("Name") != "sol-system-viewer-backend"]
    packages = python_packages(inventory, distributions)
    runtime = inventory.add("python-runtime", Path(sys.base_prefix), "LICENSE.txt", "runtime/python/LICENSE.txt")
    report = {
        "schema_version": 1, "scope": "Windows build environment; not exact bundled dependency closure",
        "python_packages": packages, "python_runtime_notice": runtime, "issues": inventory.issues,
        "build_inputs": build_inputs or {},
        "limits": ["Not legal clearance or a vulnerability audit.",
                   "Native DLL/WebView2/.NET redistribution obligations need separate review.",
                   "SSV-authored code is Apache-2.0; third-party/data clearance remains incomplete."],
    }
    write_inventory(output, report, inventory.files)


def build(root: Path, output: Path, *, console: bool = False, runtime_provenance: str | None = None,
          wheel_evidence: str | None = None) -> dict:
    if sys.platform != "win32":
        raise ValueError("Build the Windows application on Windows.")
    root = root.resolve(strict=True)
    output = output.resolve()
    if not output.is_relative_to(root / "pilot-data" / "desktop-builds"):
        raise ValueError("Use a new directory under pilot-data/desktop-builds.")
    for name, version in BUILD_TOOLS.items():
        if metadata.version(name) != version:
            raise ValueError(f"Install the recorded build tools: {name}=={version}")
    plan = asset_plan(root)
    legal_documents = read_documents(root)
    verify_documents(root / "backend", legal_documents)
    build_inputs = None
    if runtime_provenance is not None:
        from .windows_release_runtime import runtime_context
        site = Path(sysconfig.get_path("purelib")).resolve(strict=True)
        if not site.is_relative_to(root):
            raise ValueError("Use a project-local isolated release environment.")
        context = runtime_context(root, Path(sys.base_prefix), runtime_provenance)
        if context["version"] != sys.version.split()[0]:
            raise ValueError("Build interpreter differs from reviewed runtime version.")
        build_inputs = {"site_packages": site.relative_to(root).as_posix(),
                        "runtime": context, "python_version": sys.version.split()[0]}
    if wheel_evidence is not None:
        from .windows_release_notices import relative_file
        if build_inputs is None:
            raise ValueError("Wheel evidence requires an explicit reviewed release runtime.")
        path = relative_file(root, wheel_evidence)
        build_inputs["wheel_evidence"] = {"path": path.relative_to(root).as_posix(),
                                          "sha256": file_sha256(path)}
    environment, build_policy = controlled_build_environment(
        dict(os.environ), executable=sys.executable, base_prefix=sys.base_prefix, output=str(output),
    )
    tls_assets = runtime_tls_data(Path(sys.base_prefix))
    build_policy["runtime_tls_data"] = [
        {key: value for key, value in asset.items() if key != "source"} for asset in tls_assets
    ]
    output.mkdir(parents=True, exist_ok=False)
    (output / "temp").mkdir()
    (output / "build-policy.json").write_text(json.dumps(build_policy, indent=2) + "\n", encoding="utf-8")
    command = [
        sys.executable, "-I", "-m", "PyInstaller", "--onedir", "--console" if console else "--windowed", "--noupx",
        "--name", NAME, "--paths", str(root / "backend"),
        "--distpath", str(output / "dist"), "--workpath", str(output / "work"),
        "--specpath", str(output),
        "--additional-hooks-dir", str(root / "scripts" / "pyinstaller-hooks"),
        "--hidden-import", "uvicorn.logging", "--hidden-import", "uvicorn.loops.asyncio",
        "--hidden-import", "uvicorn.protocols.http.h11_impl",
        "--hidden-import", "uvicorn.lifespan.on",
    ]
    for module in ("pytest", "tkinter", "matplotlib", "pandas", "scipy", "IPython",
                   "PyQt5", "PyQt6", "PySide2", "PySide6", "webview.platforms.cef"):
        command += ["--exclude-module", module]
    for relative in sorted(plan["assets"]):
        source = root / "public" / "assets" / relative
        target = (Path("public/assets") / relative).parent.as_posix()
        command += ["--add-data", f"{source}:{target}"]
    skyfield = metadata.distribution("skyfield")
    for filename in SKYFIELD_DATA:
        source = Path(skyfield.locate_file(f"skyfield/data/{filename}"))
        if not source.is_file():
            raise ValueError("Missing bundled Skyfield time table: " + filename)
        command += ["--add-data", f"{source}:skyfield/data"]
    for asset in tls_assets:
        command += ["--add-data", f"{asset['source']}:."]
    command.append(str(root / "scripts" / "desktop-entry.py"))
    # Do not let unrelated developer tools supply native libraries to the build.
    with (output / "build.log").open("w", encoding="utf-8") as log:
        subprocess.run(command, cwd=root, env=environment, stdout=log,
                       stderr=subprocess.STDOUT, check=True)
    folder = output / "dist" / NAME
    verify_runtime_tls_data(folder, tls_assets)
    copy_documents(folder, legal_documents)
    collect_build_notices(folder / "build-environment-notices", build_inputs)
    # Keep an artifact-bound subset as well as the conservative environment record.
    # Outstanding native/legal review is reported, never converted to release approval.
    from .windows_release_notices import audit_bundle, read_rows
    notice_report, notice_files = audit_bundle(root, folder, output / "work" / NAME)
    write_inventory(folder / "bundled-software-notices", notice_report, notice_files)
    native_policy = verify_controlled_native_sources(
        notice_report, read_rows(output / "work" / NAME, "COLLECT-00.toc", 0), environment["SYSTEMROOT"],
    )
    (output / "native-source-policy.json").write_text(json.dumps(native_policy, indent=2) + "\n", encoding="utf-8")
    shutil.copyfile(root / "docs" / "desktop-package.md", folder / "READ-ME.md")
    verification = verify_bundle(folder, plan["assets"], legal_documents)
    manifest = {"schema_version": 1, "created_at_utc": datetime.now(timezone.utc).isoformat(),
                "application": NAME, "python": sys.version.split()[0], "tools": BUILD_TOOLS,
                "build_policy": build_policy, "native_source_policy": native_policy,
                "status": "local unsigned rehearsal; NOT publication approval",
                "omitted": ["owner cache", "private profiles", "kernels", "raw assets", "React build"],
                **verification}
    (folder / "package-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    archive = Path(shutil.make_archive(str(output / NAME), "zip", root_dir=folder.parent, base_dir=NAME))
    summary = {"directory": str(folder), "archive": str(archive),
               "archive_bytes": archive.stat().st_size, "archive_sha256": file_sha256(archive),
               "package_bytes": verification["bytes"], "files": verification["file_count"]}
    (output / "build-result.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New project-local build directory.")
    parser.add_argument("--console", action="store_true", help="Diagnostic build only; leave off for ordinary use.")
    parser.add_argument("--runtime-provenance", help="Project-relative reviewed upstream runtime manifest.")
    parser.add_argument("--wheel-evidence", help="Project-relative pinned local wheel/metadata input index.")
    args = parser.parse_args()
    print(json.dumps(build(resource_root(), args.output, console=args.console,
                           runtime_provenance=args.runtime_provenance, wheel_evidence=args.wheel_evidence), indent=2))


if __name__ == "__main__":
    main()
