"""Offline evidence for VC/UCRT candidates in trusted local Windows builds.

Names and PE version resources identify candidates, not authenticity or rights.
This module never follows recorded source paths, loads DLLs, checks online
signatures, or converts a package's license into a license for its native code.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path, PureWindowsPath
import re


MAX_PE_BYTES = 16 * 1024 * 1024
REFERENCES = {
    "vc_distribution": "https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files?view=msvc-170",
    "vs2022_redist": "https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution",
    "ucrt_deployment": "https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment?view=msvc-170",
}


def runtime_family(relative: str) -> str | None:
    name = PureWindowsPath(relative).name.lower()
    if re.fullmatch(r"api-ms-win-(core|crt)-[a-z0-9-]+\.dll", name):
        return "api-set-crt" if name.startswith("api-ms-win-crt-") else "api-set-core"
    if name in {"ucrtbase.dll", "ucrtbased.dll"}:
        return "ucrt"
    if re.fullmatch(r"vcruntime\d+(?:_\d+)?d?(?:-[0-9a-f]{32,64})?\.dll", name):
        return "vc-runtime"
    if re.fullmatch(r"msvcp\d+(?:_\w+)?d?(?:-[0-9a-f]{32,64})?\.dll", name):
        return "vc-cpp-runtime"
    return None


def recorded_source_category(source: str | None, owner: str, verified: bool) -> str:
    # Parse the TOC string only. No host directories or license entitlements are
    # inspected, and no username/absolute host path is copied into the report.
    parts = tuple(part.lower() for part in PureWindowsPath(source or "").parts)
    if ".." in parts or not PureWindowsPath(source or "").is_absolute():
        return "unknown-recorded-source"
    if owner == "python-runtime-recorded":
        return "python-runtime-recorded"
    if verified and owner not in {"unmapped-external", "ssv-or-generated", "namespace"}:
        return "installed-distribution-verified"
    if parts[-4:-1] == ("libheif", "libheif", "bin"):
        return "unreviewed-libheif-tools-recorded"
    if any(parts[i:i + 2] == ("windows", "system32") or
           parts[i:i + 2] == ("windows", "syswow64") for i in range(len(parts) - 1)):
        return "windows-system-directory-recorded"
    if any(parts[i:i + 3] == ("redist", "ucrt", "dlls") for i in range(len(parts) - 2)):
        return "windows-sdk-redist-layout-recorded"
    if "redist" in parts and "msvc" in parts:
        return "visual-c-redist-layout-recorded"
    return "unreviewed-external-recorded"


def read_pe_metadata(path: Path, *, parser=None) -> dict:
    """Read only a validated bundle copy, with the already-pinned build tool."""
    if not 0 < path.stat().st_size <= MAX_PE_BYTES:
        raise ValueError("Runtime candidate is empty or exceeds the PE audit limit.")
    if parser is None:
        try:
            from pefile import PE
        except ImportError as exc:
            raise RuntimeError("Runtime audit requires the existing desktop-build pefile dependency.") from exc
        parser = PE
    pe = None
    try:
        pe = parser(str(path), fast_load=True)
        pe.parse_data_directories(directories=[2])  # IMAGE_DIRECTORY_ENTRY_RESOURCE
        fixed = pe.VS_FIXEDFILEINFO
        if len(fixed) != 1 or fixed[0].Signature != 0xFEEF04BD:
            raise ValueError("Missing or ambiguous fixed-version resource.")
        value = fixed[0]
        version = ".".join(str(number) for number in (
            value.FileVersionMS >> 16, value.FileVersionMS & 0xFFFF,
            value.FileVersionLS >> 16, value.FileVersionLS & 0xFFFF,
        ))
        machine = pe.FILE_HEADER.Machine
        return {
            "file_version": version,
            "machine": f"0x{machine:04x}",
            "architecture": {0x8664: "x64", 0x14C: "x86", 0xAA64: "arm64"}.get(machine, "unknown"),
        }
    except Exception as exc:
        raise ValueError("Cannot read runtime candidate PE/version metadata: " + path.name) from exc
    finally:
        if pe is not None:
            pe.close()


def runtime_record(collected: dict, source: str | None, path: Path, *, metadata_reader=None) -> dict | None:
    family = runtime_family(collected["path"])
    if family is None:
        return None
    category = recorded_source_category(source, collected["owner"], collected["installed_source_verified"])
    return {
        **{name: collected[name] for name in ("path", "bytes", "sha256", "owner", "installed_source_verified")},
        "family": family,
        "recorded_source_category": category,
        "declared_pe_metadata": (metadata_reader or read_pe_metadata)(path),
        "redistribution_status": "needs_review",
        "official_archive_match_verified": False,
        "reason": (
            "Build records point to an unrelated tools directory; no reviewed SDK/redistributable origin."
            if category == "unreviewed-libheif-tools-recorded" else
            "Package/source identity is not a Microsoft redistribution grant; exact origin and applicable terms remain unverified."
        ),
    }


def runtime_review(records: list[dict]) -> dict:
    records = sorted(records, key=lambda row: row["path"].casefold())
    return {
        "schema_version": 1,
        "status": "needs_review" if records else "no_candidates_in_scope",
        "release_authorized": False,
        "candidate_count": len(records),
        "candidate_bytes": sum(row["bytes"] for row in records),
        "family_counts": dict(sorted(Counter(row["family"] for row in records).items())),
        "source_counts": dict(sorted(Counter(row["recorded_source_category"] for row in records).items())),
        "files": records,
        "references": REFERENCES,
        "limitations": [
            "Candidate matching covers VC runtime/STL, UCRT and core/CRT API-set names only, not every Microsoft component.",
            "PE metadata is a declaration, not authenticated vendor provenance or a vulnerability/support assessment.",
            "Recorded source paths are classified as text only; redist-shaped paths do not establish entitlement.",
            "Installed-source byte matches do not authenticate the upstream distribution or its native subcomponent terms.",
            "No Authenticode/revocation check, network request, DLL execution or host-directory read is performed.",
            "Preserved runtime/python/LICENSE.txt includes Python Windows-build conditions; it is not blanket permission for every DLL.",
            "This review neither removes files nor clears a release; a changed candidate requires renewed evidence.",
        ],
    }
