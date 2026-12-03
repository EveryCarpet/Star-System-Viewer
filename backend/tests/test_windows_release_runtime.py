import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from app import windows_release_runtime as runtime


@pytest.fixture
def runtime_case(tmp_path):
    archive = tmp_path / "python.nupkg"
    files = {"python.exe": b"synthetic executable; never executed",
             "python314.dll": b"synthetic DLL; never loaded",
             "Lib/runtime_fixture.py": b"answer = 42\n",
             "LICENSE.txt": b"original runtime notice"}
    with ZipFile(archive, "w") as bundle:
        for name, raw in files.items():
            bundle.writestr("tools/" + name, raw)
    manifest = {
        "schema_version": 1, "component": "CPython", "version": "3.14.10",
        "architecture": "x64", "archive_bytes": archive.stat().st_size,
        "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
        "archive_url": "https://api.nuget.org/fixture/not-a-real-package",
        "files": {name: {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
                  for name, raw in files.items()},
        "file_count": len(files), "expanded_bytes": sum(map(len, files.values())),
    }
    path = tmp_path / "third_party/python/provenance.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(manifest))
    return tmp_path, archive, path, manifest, files


def prepare(case):
    root, archive, path, _, _ = case
    output = root / "pilot-data/release-env/fresh"
    result = runtime.prepare(root, archive, output, path.relative_to(root).as_posix())
    return output / "tools", result


def test_prepare_exact_files_without_overwriting_or_installing(runtime_case):
    folder, result = prepare(runtime_case)
    root, archive, path, _, files = runtime_case
    assert result["system_install"] is False
    assert result["files"] == len(files)
    for name, raw in files.items():
        assert (folder / name).read_bytes() == raw
    context = runtime.runtime_context(root, folder, path.relative_to(root).as_posix())
    directory, manifest = runtime.verified_context(root, context)
    assert directory == folder and manifest["version"] == "3.14.10"
    with pytest.raises(FileExistsError):
        prepare(runtime_case)
    assert (folder / "python.exe").read_bytes() == files["python.exe"]


@pytest.mark.parametrize("damage", ["archive", "size", "manifest_hash", "outside", "escape"])
def test_preparation_fails_closed_before_output(runtime_case, damage):
    root, archive, path, manifest, _ = runtime_case
    output = root / "pilot-data/release-env/fresh"
    if damage == "archive":
        archive.write_bytes(archive.read_bytes() + b"changed")
    elif damage == "size":
        manifest["archive_bytes"] += 1
    elif damage == "manifest_hash":
        manifest["archive_sha256"] = "0" * 64
    elif damage == "outside":
        output = root / "not-release-env"
    else:
        manifest["files"]["../outside"] = manifest["files"].pop("LICENSE.txt")
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        runtime.prepare(root, archive, output, path.relative_to(root).as_posix())
    assert not output.exists()


@pytest.mark.parametrize("damage", ["binary", "stdlib", "missing", "unreviewed", "escape"])
def test_runtime_source_drift_is_rejected(runtime_case, damage):
    folder, _ = prepare(runtime_case)
    _, _, _, manifest, _ = runtime_case
    source = folder / "python314.dll"
    if damage == "binary":
        source.write_bytes(b"changed")
    elif damage == "stdlib":
        source = folder / "Lib/runtime_fixture.py"
        source.write_bytes(b"answer = 99\n")
    elif damage == "missing":
        source.unlink()
    elif damage == "unreviewed":
        source = folder / "unknown.dll"
        source.write_bytes(b"unknown")
    else:
        source = folder.parent / "outside.dll"
    with pytest.raises((ValueError, FileNotFoundError)):
        runtime.verify_source(folder, source, manifest)


def test_recorded_runtime_context_cannot_follow_changed_provenance(runtime_case):
    folder, _ = prepare(runtime_case)
    root, _, path, _, _ = runtime_case
    context = runtime.runtime_context(root, folder, path.relative_to(root).as_posix())
    path.write_text(path.read_text() + " ")
    with pytest.raises(ValueError, match="changed"):
        runtime.verified_context(root, context)


def test_windows_filename_case_does_not_change_upstream_identity(runtime_case):
    folder, _ = prepare(runtime_case)
    _, _, _, record, _ = runtime_case
    raw = (folder / "python314.dll").read_bytes()
    record["files"]["PYTHON314.DLL"] = record["files"].pop("python314.dll")
    runtime.verify_source(folder, folder / "python314.dll", record)
    assert (folder / "python314.dll").read_bytes() == raw


def test_official_runtime_receipt_matches_pinned_archive_and_preserves_windows_notice():
    root = Path(__file__).resolve().parents[2]
    path, record = runtime.load_provenance(root, "third_party/python/3.14.10/provenance.json")
    assert record["version"] == "3.14.10"
    assert record["archive_url"].startswith("https://api.nuget.org/v3-flatcontainer/python/3.14.10/")
    assert len(record["archive_sha256"]) == 64
    assert record["file_count"] == 1378
    notice = path.with_name("LICENSE.txt").read_bytes()
    assert hashlib.sha256(notice).hexdigest() == record["files"]["LICENSE.txt"]["sha256"]
    assert b"Microsoft Distributable Code" in notice
    assert b"codex-rejected-cas.pem" not in notice

