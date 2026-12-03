import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("prepare_clean_windows_test", ROOT / "scripts/prepare-clean-windows-test.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def fixture(root, member="Star-System-Viewer/Star-System-Viewer.exe"):
    archive = root / "pilot-data/desktop-builds/candidate/app.zip"
    archive.parent.mkdir(parents=True)
    with ZipFile(archive, "w") as bundle:
        bundle.writestr(member, b"test fixture, not an executable")
    for relative in ("scripts/clean-windows-acceptance.ps1", "docs/desktop-family-acceptance.md"):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("fixture")
    return archive, hashlib.sha256(archive.read_bytes()).hexdigest()


def test_stages_only_candidate_and_runner(tmp_path):
    archive, digest = fixture(tmp_path)
    output = tmp_path / "pilot-data/clean-windows/new-kit"
    module.stage(output, root=tmp_path, archive=archive, expected_sha256=digest)
    assert {p.name for p in output.iterdir()} == {
        "Star-System-Viewer.zip", "Run-Acceptance.ps1", "READ-ME.md", "expected-artifact.json"}
    assert (output / "Star-System-Viewer.zip").read_bytes() == archive.read_bytes()
    report = json.loads((output / "expected-artifact.json").read_text())
    assert report["state"] == "prepared_only_not_a_clean_machine_test"
    assert report["schema_version"] == 2
    assert report["acceptance_contract"] == "family-reference-28-offline-v1"
    assert report["automated_source_downloads"] is False
    with pytest.raises(FileExistsError):
        module.stage(output, root=tmp_path, archive=archive, expected_sha256=digest)


def test_changed_candidate_rejected_before_output(tmp_path):
    archive, digest = fixture(tmp_path)
    archive.write_bytes(archive.read_bytes() + b"altered")
    output = tmp_path / "pilot-data/clean-windows/new-kit"
    with pytest.raises(ValueError, match="checksum"):
        module.stage(output, root=tmp_path, archive=archive, expected_sha256=digest)
    assert not output.exists()


@pytest.mark.parametrize("member", ["../private.txt", "Star-System-Viewer/../private.txt",
                                    "Star-System-Viewer/C:/private.txt", "Star-System-Viewer/./file",
                                    "Star-System-Viewer/file.", "Star-System-Viewer//file"])
def test_unsafe_member_rejected(tmp_path, member):
    archive, digest = fixture(tmp_path, member)
    with pytest.raises(ValueError, match="Unsafe"):
        module.stage(tmp_path / "pilot-data/clean-windows/new-kit", root=tmp_path,
                     archive=archive, expected_sha256=digest)


def test_output_outside_kit_root_rejected(tmp_path):
    archive, digest = fixture(tmp_path)
    with pytest.raises(ValueError, match="clean-windows"):
        module.stage(tmp_path / "outside", root=tmp_path, archive=archive, expected_sha256=digest)


def test_candidate_is_pinned_to_tested_family_build():
    assert module.CANDIDATE.parent.name == "windows-20261118-family-a"
    assert module.EXPECTED_SHA256 == "8d6beedb4bcd2ec63647440e97109947795203d56eb02de774c06e2b3d9c52b2"


def test_case_insensitive_archive_collision_rejected(tmp_path):
    archive, _ = fixture(tmp_path)
    with ZipFile(archive, "a") as bundle:
        bundle.writestr("Star-System-Viewer/STAR-SYSTEM-VIEWER.EXE", b"different")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    output = tmp_path / "pilot-data/clean-windows/new-kit"
    with pytest.raises(ValueError, match="Unsafe"):
        module.stage(output, root=tmp_path, archive=archive, expected_sha256=digest)
    assert not output.exists()


def test_cloud_path_rejected_before_access(tmp_path):
    with pytest.raises(ValueError, match="local paths"):
        module.stage(tmp_path / "OneDrive/absent", root=tmp_path,
                     archive=tmp_path / "absent.zip")


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only acceptance runner")
@pytest.mark.parametrize("failure, message", [
    ("contract", "Unsupported acceptance contract"),
    ("checksum", "Candidate checksum mismatch"),
    ("size", "Candidate size mismatch"),
])
def test_runner_rejects_wrong_handoff_before_output(tmp_path, failure, message):
    # Invalid fixture ZIP is deliberate: the guards must fail BEFORE extraction/launch.
    shell = shutil.which("pwsh")
    assert shell, "Run Windows release validation in the documented PowerShell host"
    script = tmp_path / "Run-Acceptance.ps1"
    shutil.copyfile(ROOT / "scripts/clean-windows-acceptance.ps1", script)
    data = b"not an executable archive"
    (tmp_path / "Star-System-Viewer.zip").write_bytes(data)
    artifact = {"schema_version": 2, "acceptance_contract": module.ACCEPTANCE_CONTRACT,
                "automated_source_downloads": False, "candidate_bytes": len(data),
                "candidate_sha256": hashlib.sha256(data).hexdigest()}
    if failure == "contract":
        artifact["acceptance_contract"] = "old-nine-body-kit"
    elif failure == "checksum":
        artifact["candidate_sha256"] = "0" * 64
    else:
        artifact["candidate_bytes"] += 1
    (tmp_path / "expected-artifact.json").write_text(json.dumps(artifact))
    output = tmp_path / "new-run"
    result = subprocess.run([shell, "-NoProfile", "-File", str(script),
                             "-OutputDirectory", str(output), "-HostRehearsal"],
                            capture_output=True, text=True, timeout=25, cwd=tmp_path)
    assert result.returncode != 0
    assert message in result.stderr
    assert not output.exists()
