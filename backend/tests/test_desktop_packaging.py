import json
from pathlib import Path
import shutil
import sys

import pytest

from app import desktop_runtime, resource_paths
from app.desktop_packaging import NAME, SKYFIELD_DATA, asset_plan, build, verify_bundle
from app.release_licensing import LEGAL_FILES, copy_documents, read_documents


def test_resource_paths_are_not_cwd_dependent(monkeypatch, tmp_path):
    expected = Path(__file__).resolve().parents[2]
    monkeypatch.chdir(tmp_path)
    assert resource_paths.resource_root() == expected
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "bundle" / "_internal"), raising=False)
    assert resource_paths.resource_root() == tmp_path / "bundle" / "_internal"


def test_private_profile_survives_package_relocation(monkeypatch, tmp_path):
    assert desktop_runtime.default_profile() == desktop_runtime.PROJECT_ROOT / "pilot-data" / "desktop"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local-data"))
    before = desktop_runtime.default_profile()
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "new-version"), raising=False)
    monkeypatch.chdir(tmp_path)
    assert desktop_runtime.default_profile() == before == tmp_path / "local-data" / "StarSystemViewer" / "profile"
    # Path discovery alone never creates data outside the explicit test profile.
    assert not before.exists()


@pytest.mark.parametrize("value", ["", "relative-home"])
def test_frozen_profile_requires_absolute_local_app_data(monkeypatch, value):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setenv("LOCALAPPDATA", value)
    with pytest.raises(ValueError, match="LOCALAPPDATA"):
        desktop_runtime.default_profile()


def test_explicit_profile_remains_available_without_local_app_data(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    options = desktop_runtime.DesktopOptions(tmp_path / "explicit")
    assert desktop_runtime.prepare_profile(options) == tmp_path / "explicit"


def test_time_table_allowlist_never_collects_skyfield_test_kernels():
    assert SKYFIELD_DATA == ("iers.npz", "delta_t.npz", "historic_deltat.npy",
                            "morrison_stephenson_deltat.npy", "nutation.npz")
    assert all(Path(name).suffix in {".npy", ".npz"} for name in SKYFIELD_DATA)


@pytest.fixture
def package(tmp_path):
    root = Path(__file__).resolve().parents[2]
    plan = asset_plan(root)
    folder = tmp_path / "bundle"
    for relative in plan["assets"]:
        target = folder / "_internal/public/assets" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / "public/assets" / relative, target)
    (folder / f"{NAME}.exe").write_bytes(b"MZ test placeholder, not executable")
    documents = read_documents(root)
    copy_documents(folder, documents)
    return folder, plan["assets"], documents


def test_package_hashes_and_asset_graph(package):
    folder, assets, documents = package
    report = verify_bundle(folder, assets, documents)
    assert report["asset_count"] == len(assets)
    assert report["file_count"] == len(assets) + 1 + len(LEGAL_FILES)
    assert report["bytes"] > 0
    assert len(report["files"][f"{NAME}.exe"]["sha256"]) == 64


@pytest.mark.parametrize("relative", [
    "owner.sqlite3", "owner.sqlite3-wal", ".env", "_internal/test.bsp",
    "profile.json", "_internal/raw.tif", "node_modules/private.txt",
])
def test_package_rejects_private_raw_and_kernel_files(package, relative):
    folder, assets, documents = package
    unwanted = folder / relative
    unwanted.parent.mkdir(parents=True, exist_ok=True)
    unwanted.write_bytes(b"test")
    with pytest.raises(ValueError, match="Private/raw"):
        verify_bundle(folder, assets, documents)


def test_package_refuses_extra_public_asset(package):
    folder, assets, documents = package
    (folder / "_internal/public/assets/private-note.txt").write_text("test")
    with pytest.raises(ValueError, match="Unexpected packaged"):
        verify_bundle(folder, assets, documents)


def test_package_refuses_changed_asset(package):
    folder, assets, documents = package
    target = folder / "_internal/public/assets/js/pilot-client.mjs"
    target.write_text(target.read_text(encoding="utf-8") + "\n// changed", encoding="utf-8")
    with pytest.raises(ValueError, match="differ"):
        verify_bundle(folder, assets, documents)


@pytest.mark.parametrize("name", LEGAL_FILES)
@pytest.mark.parametrize("damage", ["missing", "changed"])
def test_package_rejects_missing_or_changed_legal_documents(package, name, damage):
    folder, assets, documents = package
    path = folder / name
    if damage == "missing":
        path.unlink()
    else:
        path.write_bytes(path.read_bytes() + b"\nChanged fixture\n")
    with pytest.raises(ValueError, match="document|Apache"):
        verify_bundle(folder, assets, documents)


def test_build_output_stays_in_project(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "platform", "win32")
    with pytest.raises(ValueError, match="desktop-builds"):
        build(tmp_path, tmp_path / "not-a-build-folder")


def test_profile_reopen_preserves_science_and_private_markers(tmp_path):
    profile = tmp_path / "profile"
    options = desktop_runtime.DesktopOptions(profile, 8766)
    desktop_runtime.prepare_profile(options)
    (profile / "webview").mkdir()
    marker = profile / "webview" / "synthetic-marker"
    marker.write_bytes(b"retain across upgrades")
    first_manifest = json.loads((profile / "profile.json").read_text())
    desktop_runtime.prepare_profile(options)
    assert marker.read_bytes() == b"retain across upgrades"
    assert json.loads((profile / "profile.json").read_text()) == first_manifest
