"""Attach recipient documents to a verified candidate without rebuilding its app."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import shutil
import stat
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .release_checks import file_sha256
from .windows_distribution_review import ROOT, read_json, render_guide, review
from .windows_release_notices import native_members, relative_file

NAME = "Star-System-Viewer"
INFORMATION = "docs/release/windows-recipient-information.md"
PYTHON_NOTICE = "runtime/python/LICENSE.txt"


def output_path(root: Path, output: Path) -> Path:
    output = Path(os.path.abspath(output))
    base = root / "pilot-data/desktop-delivery"
    if (output == base or not output.is_relative_to(base)
            or any(p.casefold().startswith("onedrive") for p in output.parts)):
        raise ValueError("Use a NEW directory below project pilot-data/desktop-delivery.")
    current = root
    for part in output.relative_to(root).parts:
        current /= part
        try:
            # exists() can be false for a dangling Windows junction; inspect the link itself.
            info = current.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Linked recipient output is not allowed.")
    if output.exists():
        raise FileExistsError("Preserve prior evidence; output already exists.")
    return output


def start_page(report: dict) -> str:
    """Self-contained HTML: no scripts, fonts, trackers or automatic web requests."""
    esc = html.escape
    lines = ['<!doctype html><html lang="en"><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>Star System Viewer - Windows candidate</title>',
             '<style>body{max-width:70ch;margin:2rem auto;padding:0 1rem;font:18px Georgia,serif;',
             'line-height:1.55;color:#222;background:#faf8f2}a{color:#174f8c}code{overflow-wrap:anywhere}',
             'section{border-top:1px solid #aaa;padding-top:1rem}li{margin:.5rem 0}</style>',
             '<body><h1>Star System Viewer</h1>',
             '<p><strong>Unsigned Windows candidate. Public release has not been approved.</strong></p>',
             '<p>Extract the entire folder, then double-click Star-System-Viewer.exe. Keep all files together.',
             ' You do not need to install Python, Node or Docker. Windows 10/11 x64,',
             ' .NET Framework 4.6.2+ and a current Microsoft Edge WebView2 Runtime remain prerequisites.',
             ' Nothing here installs them automatically. Do not bypass operating-system security warnings.</p>',
             '<p>Close another SSV desktop instance if the saved-profile port is occupied.',
             ' Do not change the port or delete your profile to work around it.</p>',
             '<ul><li><a href="READ-ME.md">Application instructions and data limitations</a></li>',
             '<li><a href="recipient-documents/PACKAGING-CHANGES.md">Packaging changes and source availability</a></li>',
             '<li><a href="recipient-documents/DEPENDENCIES.md">Full component review</a></li>',
             '<li><a href="recipient-documents/PYTHON-LICENSE.txt">Original Python license and Windows conditions</a></li>',
             '<li><a href="bundled-software-notices/notice-texts.zip">All original dependency notices</a></li>',
             '<li><a href="LICENSE">SSV Apache-2.0 license</a> and <a href="LICENSING.md">its scope</a></li></ul>',
             '<p>These are separate licenses. Microsoft restrictions concern its components, not SSV source.',
             ' This page is not an agreement accepted on your behalf or a statement of legal clearance.</p>',
             '<p>This page works offline. Only clicking an upstream source link below contacts that site.</p>',
             '<h2>Other-laptop acceptance checklist (about 15 minutes)</h2>',
             '<p>Use a separate Windows 10/11 x64 computer. Record Windows version, GPU and display resolution.',
             ' Keep your existing profile and export Saved places before testing an upgrade.</p>',
             '<ol><li>Extract the complete ZIP to a local folder. Launch the executable without Python, Node or Docker.',
             ' If Windows blocks it or a prerequisite is missing, record the exact message; do not bypass security.</li>',
             '<li>With internet disconnected, verify the map appears. Search Earth, then Mare Tranquillitatis,',
             ' then Ceres. Check Moon texture/labels, camera rotation/zoom, pause/resume and Return to now.',
             ' Moon/asteroid references are fixed-epoch, not current positions.</li>',
             '<li>Create a test lunar pin and bookmark. Export Saved places using the real Windows Save dialog.',
             ' Close the app normally, reopen, and verify both remain. Import that backup using the real Open dialog;',
             ' verify the saved names and lunar location.</li>',
             '<li>Close the app. Move only the extracted program folder to another local directory, reopen it',
             ' and confirm the same saved places remain. Never move/delete the private profile to do this.</li>',
             '<li>Reconnect internet if desired and enable the CelesTrak sample once. Report loaded/stale/unavailable',
             ' status accurately; do not repeatedly retry or clear its cache. Network failure must leave the map usable.</li>',
             '<li>Resize/maximize the window on your actual screen. Record missing map, clipped controls, crashes',
             ' or slow lunar movement. Send pass/fail for each step and exact errors, not your private profile.</li></ol>',
             '<p>This checklist is not marked passed by automated tests on the developer computer.</p>',
             '<h2>Components and exact-version sources</h2>']
    for item in report["components"]:
        lines.extend(['<section><h3>' + esc(item["id"]) + '</h3>', '<p>' + esc(item["review_note"]) + '</p>'])
        if item.get("source_url"):
            url = item["source_url"]
            parsed = urlsplit(url)
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError("Recipient source links must be public HTTPS URLs.")
            lines.append('<p><a rel="noreferrer" href="' + esc(url, quote=True) + '">Exact source / upstream documentation</a></p>')
        lines.extend(['<p>Preserved evidence in the notice archive:</p><ul>',
                      *('<li><code>' + esc(path) + '</code></li>' for path in item["notice_paths"]), '</ul></section>'])
    lines.extend(['<h2>Remaining release action</h2><ul>',
                  *('<li>' + esc(item["action"]) + '</li>' for item in report["open_actions"]),
                  '</ul><p>Separate-machine acceptance, scientific-asset review and owner publication approval',
                  ' remain separate checks. The application and all original notices were preserved unchanged.</p>',
                  '</body></html>'])
    return "\n".join(lines) + "\n"


def record(path: Path) -> dict:
    return {"bytes": path.stat().st_size, "sha256": file_sha256(path)}


def verify_tree(folder: Path, expected: dict) -> None:
    native_members(folder)  # Also rejects linked files/directories and excessive membership.
    names = {path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file()}
    if names != set(expected):
        raise ValueError("Recipient package membership changed.")
    for name, item in expected.items():
        if record(relative_file(folder, name)) != item:
            raise ValueError("Recipient package bytes changed: " + name)


def verify_archive(archive: Path, expected: dict) -> None:
    with ZipFile(archive) as bundle:
        wanted = {NAME + "/" + name: item for name, item in expected.items()}
        if len(bundle.infolist()) != len(wanted) or set(bundle.namelist()) != set(wanted):
            raise ValueError("Recipient ZIP membership differs from the verified tree.")
        for name, item in wanted.items():
            entry = bundle.getinfo(name)
            if entry.file_size != item["bytes"]:
                raise ValueError("Recipient ZIP size differs: " + name)
            with bundle.open(entry) as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if digest != item["sha256"]:
                raise ValueError("Recipient ZIP hash differs: " + name)


def prepare(root: Path, package: Path, output: Path) -> dict:
    root = root.resolve(strict=True)
    output = output_path(root, output)
    # Match review's lexical normalization for CLI paths such as ../pilot-data/.
    # The review still enforces project containment and rejects linked inputs.
    package = Path(os.path.abspath(package))
    report, _ = review(root, package)
    manifest_path = relative_file(package, "package-manifest.json")
    original_files = {**read_json(manifest_path)["files"], "package-manifest.json": record(manifest_path)}
    information = relative_file(root, INFORMATION).read_bytes()
    with ZipFile(relative_file(package, "bundled-software-notices/notice-texts.zip")) as archive:
        python_license = archive.read(PYTHON_NOTICE)
    # Resolve only the handoff we actually perform; never treat packing notices as consent.
    report = {**report, "status": "recipient_documents_attached_release_conditions_open",
              "open_actions": [item for item in report["open_actions"] if item["id"] != "recipient-notice-handoff"],
              "completed_actions": ["Recipient guide, versioned source links, original Python license and packaging summary included."]}
    documents = {
        "START-HERE.html": start_page(report).encode("utf-8"),
        "recipient-documents/DEPENDENCIES.md": render_guide(report).encode("utf-8"),
        "recipient-documents/PACKAGING-CHANGES.md": information,
        "recipient-documents/PYTHON-LICENSE.txt": python_license,
        "recipient-documents/review.json": (json.dumps(report, indent=2) + "\n").encode("utf-8"),
    }
    if {name.casefold() for name in original_files} & {name.casefold() for name in documents}:
        raise ValueError("Recipient documents must not replace an original package file.")
    output.mkdir(parents=True, exist_ok=False)
    marker = output / "INCOMPLETE.txt"
    marker.write_text("Preparation incomplete. Do not distribute this directory.\n", encoding="utf-8")
    folder = output / NAME
    folder.mkdir()
    for name, item in original_files.items():
        source = relative_file(package, name)
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        if record(target) != item:
            raise ValueError("Original package changed during copy: " + name)
    for name, raw in documents.items():
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(raw)
    expected = {**original_files, **{name: {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
                                   for name, raw in documents.items()}}
    verify_tree(folder, expected)
    archive_path = output / (NAME + "-Windows-candidate.zip")
    # Fixed ZIP timestamps/order make document-only repackaging reproducible.
    with ZipFile(archive_path, "x", compression=ZIP_DEFLATED) as archive:
        for name in sorted(expected):
            info = ZipInfo(NAME + "/" + name, date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, relative_file(folder, name).read_bytes())
    verify_archive(archive_path, expected)
    result = {"schema_version": 1, "status": report["status"], "release_authorized": False,
              "application_rebuilt": False, "original_files_unchanged": True,
              "base_manifest_sha256": original_files["package-manifest.json"]["sha256"],
              "executable_sha256": original_files[NAME + ".exe"]["sha256"],
              "original_file_count": len(original_files), "added_documents": sorted(documents),
              "archive": {"name": archive_path.name, **record(archive_path)}, "files": expected,
              "completed_actions": report["completed_actions"], "open_actions": report["open_actions"],
              "scope": "Additive recipient documents only; original manifest covers base files, this receipt covers the complete ZIP. Not a new GUI or clean-machine test."}
    with (output / "delivery-manifest.json").open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(result, indent=2) + "\n")
    marker.unlink()
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = prepare(ROOT, args.package.absolute(), args.output)
    print(json.dumps({key: result[key] for key in ("status", "original_file_count", "added_documents", "archive", "open_actions")}, indent=2))
    return 2  # Documents delivered, but remaining terms and publication are not approved.


if __name__ == "__main__":
    raise SystemExit(main())
