import hashlib
import json
from zipfile import ZipFile

import pytest

from app import windows_distribution_review as review
from app.windows_release_notices import bind_runtime_provenance


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


@pytest.fixture
def candidate(tmp_path):
    package = tmp_path / "pilot-data/candidate"
    package.mkdir(parents=True)
    (package / "Star-System-Viewer.exe").write_bytes(b"synthetic; never executed")
    (package / "_internal").mkdir()
    (package / "_internal/library.pyd").write_bytes(b"synthetic; never loaded")
    folder = package / "bundled-software-notices"
    folder.mkdir()
    notices = {"python/fixture/LICENSE": b"synthetic upstream notice"}
    with ZipFile(folder / "notice-texts.zip", "w") as archive:
        for name, raw in notices.items():
            archive.writestr(name, raw)
    audit = {"archive_sha256": digest((folder / "notice-texts.zip").read_bytes()),
             "python_packages": [{"name": "fixture", "version": "1"}],
             "notice_file_count": 1, "collected_files": [
                 {"path": "Star-System-Viewer.exe", "native": True},
                 {"path": "_internal/library.pyd", "native": True,
                  "sha256": digest(b"synthetic; never loaded"), "runtime_source_verified": True}],
             "native_wheel_review": {"reviewed_wheels": []}}
    audit_path = folder / "inventory.json"
    audit_path.write_text(json.dumps(audit))
    files = {path.relative_to(package).as_posix(): {"bytes": path.stat().st_size,
             "sha256": digest(path.read_bytes())} for path in package.rglob("*") if path.is_file()}
    (package / "package-manifest.json").write_text(json.dumps({"files": files}))
    policy = {"schema_version": 1, "publication_authorized": False,
              "artifact": {"pinned_files": {name: digest((package / name).read_bytes()) for name in
                  ("Star-System-Viewer.exe", "package-manifest.json", "bundled-software-notices/inventory.json",
                   "bundled-software-notices/notice-texts.zip")}},
              "package_versions": {"fixture": "1"},
              "notice_files": {name: {"bytes": len(raw), "sha256": digest(raw)} for name, raw in notices.items()},
              "components": [{"id": "fixture 1", "notice_paths": list(notices), "review_note": "Original fixture."}],
              "open_actions": [{"id": "terms", "action": "Pending recipient conditions."}]}
    policy_path = tmp_path / review.POLICY
    policy_path.parent.mkdir(parents=True)
    policy_path.write_text(json.dumps(policy))
    return tmp_path, package, policy, policy_path


def test_verified_notices_do_not_authorize_release(candidate):
    root, package, _, _ = candidate
    before = {p: p.read_bytes() for p in package.rglob("*") if p.is_file()}
    report, guide = review.review(root, package)
    assert report["status"] == "notice_evidence_verified_release_conditions_open"
    assert report["release_authorized"] is False
    assert report["preserved_notice_files"] == report["verified_native_dependency_files"] == 1
    assert report["open_actions"] and "Pending recipient conditions" in guide
    assert "Original fixture" in guide
    assert {p: p.read_bytes() for p in package.rglob("*") if p.is_file()} == before


@pytest.mark.parametrize("name", ["Star-System-Viewer.exe", "package-manifest.json",
                                  "bundled-software-notices/inventory.json", "bundled-software-notices/notice-texts.zip",
                                  "_internal/library.pyd"])
def test_changed_artifact_rejected(candidate, name):
    root, package, _, _ = candidate
    (package / name).write_bytes((package / name).read_bytes() + b"changed")
    with pytest.raises(ValueError, match="differs"):
        review.review(root, package)


@pytest.mark.parametrize("name", ["extra.dll", "personal.sqlite3"])
def test_extra_native_or_private_file_rejected(candidate, name):
    root, package, _, _ = candidate
    (package / name).write_bytes(b"must not enter a release")
    with pytest.raises(ValueError, match="membership|Unexpected"):
        review.review(root, package)


@pytest.mark.parametrize("damage", ["version", "notice-hash", "missing-component", "missing-notice", "clearance"])
def test_policy_cannot_hide_changed_or_missing_evidence(candidate, damage):
    root, package, policy, path = candidate
    if damage == "version":
        policy["package_versions"]["fixture"] = "2"
    elif damage == "notice-hash":
        policy["notice_files"]["python/fixture/LICENSE"]["sha256"] = "0" * 64
    elif damage == "missing-component":
        policy["components"] = []
    elif damage == "missing-notice":
        policy["components"][0]["notice_paths"] = ["absent"]
    else:
        policy["publication_authorized"] = True
    path.write_text(json.dumps(policy))
    with pytest.raises(ValueError):
        review.review(root, package)


def test_escaping_package_rejected_before_reading(candidate):
    root, _, _, _ = candidate
    with pytest.raises(ValueError, match="project-local"):
        review.review(root, root.parent / "outside-ssv")


def test_archive_size_budget(candidate, monkeypatch):
    root, package, _, _ = candidate
    monkeypatch.setattr(review, "MAX_NOTICE_BYTES", 1)
    with pytest.raises(ValueError, match="oversized"):
        review.review(root, package)


def test_verified_python_and_wheel_provenance_not_microsoft_grant():
    paths = ("_internal/VCRUNTIME140.dll", "_internal/numpy.libs/msvcp140-hash.dll", "_internal/ucrtbase.dll")
    rows = [{"path": p, "sha256": str(i) * 64, "official_archive_match_verified": False,
             "redistribution_status": "needs_review"} for i, p in enumerate(paths)]
    ledger = {"files": rows}
    collected = [{**row, "runtime_source_verified": i == 0} for i, row in enumerate(rows)]
    wheel = {"reviewed_wheels": [{"native_files": [rows[1]]}]}
    bind_runtime_provenance(ledger, collected, wheel)
    assert ledger["upstream_archive_matches"] == 2
    assert [r["upstream_archive_provenance"] for r in rows] == [
        "verified_python_archive", "verified_dependency_wheel", "unverified"]
    assert all(r["official_archive_match_verified"] is False and r["redistribution_status"] == "needs_review" for r in rows)
    collected[0]["sha256"] = "changed"
    bind_runtime_provenance(ledger, collected, wheel)
    assert ledger["upstream_archive_matches"] == 1
    assert rows[0]["upstream_archive_provenance"] == "unverified"
    assert rows[0]["reason"].startswith("No matching upstream archive evidence")
