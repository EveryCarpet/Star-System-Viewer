import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tomllib

import pytest

from app.release_licensing import (
    APACHE_TEXT_SHA256, LEGAL_FILES, MAX_DOCUMENT_BYTES,
    copy_documents, read_documents, verify_documents,
)

ROOT = Path(__file__).resolve().parents[2]


def test_canonical_license_and_backend_package_copies():
    documents = read_documents(ROOT)
    assert hashlib.sha256(documents["LICENSE"].replace(b"\r\n", b"\n")).hexdigest() == APACHE_TEXT_SHA256
    report = verify_documents(ROOT / "backend", documents)
    assert set(report) == set(LEGAL_FILES)
    assert all(item["bytes"] > 0 for item in report.values())


def test_metadata_only_licenses_the_application_and_keeps_frontend_private():
    project = tomllib.loads((ROOT / "backend/pyproject.toml").read_text())["project"]
    assert project["license"] == "Apache-2.0"
    assert set(project["license-files"]) == set(LEGAL_FILES)
    frontend = json.loads((ROOT / "frontend/package.json").read_text())
    assert frontend["license"] == "Apache-2.0"
    assert frontend["private"] is True


def test_copy_is_exact_and_refuses_overwrite(tmp_path):
    documents = read_documents(ROOT)
    target = tmp_path / "package"
    copy_documents(target, documents)
    verify_documents(target, documents)
    with pytest.raises(FileExistsError):
        copy_documents(target, documents)
    verify_documents(target, documents)


def test_incomplete_expected_set_fails_without_writing(tmp_path):
    with pytest.raises(ValueError, match="complete"):
        copy_documents(tmp_path / "package", {"LICENSE": b"fixture"})
    assert not (tmp_path / "package").exists()
    with pytest.raises(ValueError, match="complete"):
        verify_documents(ROOT, {})


@pytest.mark.parametrize("damage", ["empty", "oversized", "missing"])
def test_document_input_failures(tmp_path, damage):
    copy_documents(tmp_path, read_documents(ROOT))
    path = tmp_path / "NOTICE"
    if damage == "missing":
        path.unlink()
    else:
        path.write_bytes(b"" if damage == "empty" else b"x" * (MAX_DOCUMENT_BYTES + 1))
    with pytest.raises(ValueError, match="document"):
        read_documents(tmp_path)


def test_license_text_accepts_git_crlf_without_modifying_source(tmp_path):
    documents = read_documents(ROOT)
    documents["LICENSE"] = documents["LICENSE"].replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    copy_documents(tmp_path, documents)
    assert read_documents(tmp_path)["LICENSE"] == documents["LICENSE"]


def test_changed_apache_text_is_rejected(tmp_path):
    copy_documents(tmp_path, read_documents(ROOT))
    (tmp_path / "LICENSE").write_bytes(b"Not the Apache license")
    with pytest.raises(ValueError, match="unmodified"):
        read_documents(tmp_path)


def test_symlink_source_and_destination_are_rejected(monkeypatch, tmp_path):
    documents = read_documents(ROOT)
    original = Path.is_symlink
    # Simulate an NTFS symlink without requiring Windows developer-mode privileges.
    monkeypatch.setattr(Path, "is_symlink", lambda path: path.name == "NOTICE" or original(path))
    with pytest.raises(ValueError, match="unsafe"):
        read_documents(ROOT)
    with pytest.raises(FileExistsError):
        copy_documents(tmp_path, documents)
    assert not list(tmp_path.iterdir())


def test_docker_recipe_includes_only_named_license_documents():
    dockerfile = (ROOT / "Dockerfile").read_text()
    ignore = (ROOT / ".dockerignore").read_text().splitlines()
    assert f"COPY {' '.join(LEGAL_FILES)} /app/" in dockerfile
    assert all("!" + name in ignore for name in LEGAL_FILES)
    assert "COPY . " not in dockerfile


def test_release_boundary_preserves_unresolved_rights_and_local_asset_identity():
    report = json.loads((ROOT / "docs/release/distribution-boundary.json").read_text())
    assert report["code_license"] == "Apache-2.0"
    for field in ("release_authorized", "history_reviewed", "secret_review_complete",
                  "exact_binary_dependency_closure_reviewed"):
        assert report[field] is False
    for category in report["categories"]:
        for item in category.get("files", []):
            path = (ROOT / item["path"]).resolve(strict=True)
            assert path.is_relative_to(ROOT)
            assert path.stat().st_size == item["bytes"]
            assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"]
    assert report["remaining_gates"]


def test_license_check_cli_is_offline_and_not_release_approval():
    completed = subprocess.run(
        [sys.executable, "-m", "app.release_licensing", "--root", str(ROOT)],
        cwd=ROOT / "backend", check=True, capture_output=True, text=True,
    )
    report = json.loads(completed.stdout)
    assert report["status"] == "passed"
    assert report["release_authorized"] is False
    assert set(report["files"]) == set(LEGAL_FILES)
