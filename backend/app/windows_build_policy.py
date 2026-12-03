"""Controlled Windows build inputs; no changes to the parent process environment."""
from __future__ import annotations

from collections import Counter
import base64
import hashlib
from pathlib import Path, PureWindowsPath
import re


def runtime_tls_data(base_prefix: Path, *, ssl_module=None) -> list[dict]:
    """Preserve a known runtime-required public certificate file, never remove its SSL hook."""
    if ssl_module is None:
        import ssl as ssl_module
    name = "codex-rejected-cas.pem"
    constructor = getattr(ssl_module.SSLContext.__new__, "__code__", None)
    if constructor is None or name not in constructor.co_consts:
        return []
    source = Path(ssl_module.__file__).parent / name
    if any(part.lower().startswith("onedrive") for part in source.parts):
        raise ValueError("TLS runtime data cannot come from OneDrive.")
    if not source.resolve().is_relative_to(base_prefix.resolve()) or source.is_symlink():
        raise ValueError("Required TLS data must be inside the selected Python runtime.")
    with source.open("rb") as stream:
        raw = stream.read(128 * 1024 + 1)
    # TRUSTED CERTIFICATE can carry OpenSSL reject attributes. Never rewrite it
    # as CERTIFICATE or re-encode its payload: that would change trust policy.
    pattern = rb"-----BEGIN (CERTIFICATE|TRUSTED CERTIFICATE)-----\s+([A-Za-z0-9+/=\s]+?)-----END \1-----"
    blocks = re.findall(pattern, raw)
    remainder = re.sub(pattern, b"", raw).strip()
    if not raw or len(raw) > 128 * 1024 or not blocks or remainder:
        raise ValueError("TLS runtime input must contain only bounded public PEM certificates, not keys.")
    for _, block in blocks:
        base64.b64decode(re.sub(rb"\s", b"", block), validate=True)
    return [{"source": source, "destination": name, "bytes": len(raw),
             "pem_labels": [label.decode("ascii") for label, _ in blocks],
             "sha256": hashlib.sha256(raw).hexdigest(), "redistribution_status": "needs_review"}]


def verify_runtime_tls_data(folder: Path, assets: list[dict]) -> None:
    for asset in assets:
        path = folder / "_internal" / asset["destination"]
        if path.stat().st_size != asset["bytes"] or hashlib.sha256(path.read_bytes()).hexdigest() != asset["sha256"]:
            raise ValueError("Bundled TLS data differs from the selected runtime input.")


def absolute_windows_path(value: str) -> PureWindowsPath:
    path = PureWindowsPath(value)
    if (not path.is_absolute() or len(path.drive) != 2 or ";" in value
            or ".." in path.parts or any(part.lower().startswith("onedrive") for part in path.parts)):
        raise ValueError("Build paths must be absolute local non-OneDrive Windows paths.")
    return path


def controlled_build_environment(environment: dict, *, executable: str,
                                 base_prefix: str, output: str) -> tuple[dict, dict]:
    # Windows keys are case-insensitive. Do not preserve alternate-case overrides.
    inherited = {key.upper(): value for key, value in environment.items()}
    system = absolute_windows_path(inherited.get("SYSTEMROOT", ""))
    interpreter = absolute_windows_path(executable)
    runtime = absolute_windows_path(base_prefix)
    destination = absolute_windows_path(output)
    paths = list(dict.fromkeys(str(path) for path in (
        interpreter.parent, runtime, system / "System32", system,
    )))
    removed = {key for key in inherited if key.startswith(("PYTHON", "PYINSTALLER", "_PYI"))
               or key in {"PATH", "VIRTUAL_ENV", "PYI_LOG_LEVEL"}}
    child = {key: value for key, value in inherited.items() if key not in removed}
    child.update({
        "PATH": ";".join(paths), "SYSTEMROOT": str(system), "WINDIR": str(system),
        "PYTHONNOUSERSITE": "1",
        "PYINSTALLER_CONFIG_DIR": str(destination / "tool-cache"),
        "TEMP": str(destination / "temp"), "TMP": str(destination / "temp"),
    })
    receipt = {
        "schema_version": 1, "policy": "controlled-windows-native-search-v1",
        "target": "Windows 10/11 x64; not a clean-machine certification",
        "inherited_path_used": False, "python_isolated_mode": True,
        "search_path_roles": ["venv-interpreter-directory", "python-base-runtime",
                              "windows-system32", "windows-root"],
        "removed_override_names": sorted(removed),
        "temporary_files": "build-local temp/", "pyinstaller_cache": "build-local tool-cache/",
        "limitations": ["Python/dependency inputs are reused, not a fresh environment or reproducible-build claim.",
                       "Package hooks can add search directories; actual collected sources are checked separately."],
    }
    return child, receipt


def verify_controlled_native_sources(report: dict, collect_rows: list, systemroot: str) -> dict:
    """Reject unexpected provenance before ZIP creation; never delete collected DLLs."""
    system = absolute_windows_path(systemroot)
    sources = {}
    for destination, source, kind in collect_rows:
        name = destination.replace("\\", "/")
        if kind != "EXECUTABLE":
            name = "_internal/" + name
        sources[name.casefold()] = PureWindowsPath(source or "")
    counts = Counter()
    checked = 0
    for row in report["collected_files"]:
        if not row["native"]:
            continue
        checked += 1
        if row["path"].casefold() not in sources:
            raise ValueError("Native build source record is missing: " + row["path"])
        if row["kind"] == "EXECUTABLE" and row["path"] == "Star-System-Viewer.exe" and row["owner"] == "ssv-or-generated":
            category = "generated-executable"
        elif row["owner"] == "python-runtime-recorded":
            category = ("upstream-archive-verified-python-runtime" if row.get("runtime_source_verified")
                        else "recorded-python-runtime")
        elif row["installed_source_verified"]:
            category = "verified-installed-distribution"
        else:
            # On Win10/11 PyInstaller may still collect the OS UCRT. Permit only
            # that exact system source, not a similarly named tools-directory DLL.
            source = sources[row["path"].casefold()]
            if (row["path"].casefold() == "_internal/ucrtbase.dll"
                    and source == system / "System32" / "ucrtbase.dll"):
                category = "recorded-system-ucrt"
            else:
                raise ValueError("Unreviewed native source blocks ZIP creation: " + row["path"])
        counts[category] += 1
    if checked != report["native_file_count"]:
        raise ValueError("Native source policy count differs from artifact audit.")
    return {
        "status": "passed-source-policy-not-redistribution-clearance",
        "native_file_count": checked, "source_categories": dict(sorted(counts.items())),
        "removed_or_replaced_files": 0, "release_authorized": False,
    }
