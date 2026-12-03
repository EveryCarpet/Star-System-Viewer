"""Release snapshots must not inherit the private working directory or Git history."""
import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("prepare_github_source", ROOT / "scripts/prepare-github-source.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def fixture(root, extra=None):
    files = {"README.md": "SSV source fixture\n", "backend/app/main.py": "# synthetic source\n"}
    files.update(extra or {})
    for name, value in files.items():
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(value, encoding="utf-8")
    manifest = root / module.MANIFEST
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({"schema_version": 1, "files": sorted(files)}), encoding="utf-8")
    return files


def test_exact_source_export_no_history_or_unlisted_private_data(tmp_path):
    files = fixture(tmp_path)
    # Mere presence does not authorize export. The allowlist never opens these.
    for relative in (".git/config", "backend/science.sqlite3", "pilot-data/private.json", ".env"):
        file = tmp_path / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("private test marker")
    output = tmp_path / "pilot-data/github-source/a"
    report = module.prepare(output, root=tmp_path)
    assert not report["history_included"] and not report["published"]
    assert set(report["files"]) == set(files)
    archive = output / "Star-System-Viewer-source.zip"
    with ZipFile(archive) as bundle:
        assert set(bundle.namelist()) == {"Star-System-Viewer/" + name for name in files}
        for name, text in files.items():
            original = (tmp_path / name).read_bytes()
            assert bundle.read("Star-System-Viewer/" + name) == original
            assert report["files"][name]["sha256"] == hashlib.sha256(original).hexdigest()
    second = module.prepare(tmp_path / "pilot-data/github-source/b", root=tmp_path)
    assert second["archive_sha256"] == report["archive_sha256"]
    with pytest.raises(FileExistsError):
        module.prepare(output, root=tmp_path)


def scientific_fixture(root):
    asset = "public/assets/data/synthetic.json"
    fixture(root, {asset: "{}", "docs/release/scientific-assets.json": "{}"})
    raw = (root / asset).read_bytes()
    policy = {"schema_version": 1, "release_authorized": False,
              "groups": [{"files": [{"path": asset, "bytes": len(raw),
                                     "sha256": hashlib.sha256(raw).hexdigest()}]}],
              "open_findings": [{"id": "synthetic-unresolved-provenance"}]}
    return policy


def test_export_binds_science_review_without_claiming_clearance(tmp_path):
    policy = scientific_fixture(tmp_path)
    (tmp_path / "docs/release/scientific-assets.json").write_text(json.dumps(policy))
    report = module.prepare(tmp_path / "pilot-data/github-source/science", root=tmp_path)
    assert report["scientific_input_review"] == {
        "reviewed_files": 1, "physical_assets": 1, "release_authorized": False,
        "open_findings": ["synthetic-unresolved-provenance"]}


@pytest.mark.parametrize("problem", ["changed", "unreviewed", "duplicate", "missing", "approval",
                                     "schema", "malformed", "empty", "finding"])
def test_science_review_rejects_before_writing_export(tmp_path, problem):
    policy = scientific_fixture(tmp_path)
    item = policy["groups"][0]["files"][0]
    if problem == "changed":
        item["sha256"] = "0" * 64
    elif problem == "unreviewed":
        other = (tmp_path / "README.md").read_bytes()
        item.update(path="README.md", bytes=len(other), sha256=hashlib.sha256(other).hexdigest())
    elif problem == "duplicate":
        policy["groups"][0]["files"].append(item.copy())
    elif problem == "missing":
        item["path"] = "public/assets/data/not-exported.json"
    elif problem == "approval":
        policy["release_authorized"] = True
    elif problem == "schema":
        policy["schema_version"] = 2
    elif problem == "malformed":
        policy = []
    elif problem == "empty":
        policy["groups"] = []
    elif problem == "finding":
        policy["open_findings"] = [None]
    (tmp_path / "docs/release/scientific-assets.json").write_text(json.dumps(policy))
    output = tmp_path / "pilot-data/github-source/rejected"
    with pytest.raises(ValueError):
        module.prepare(output, root=tmp_path)
    assert not output.exists()


def test_scientific_asset_cannot_export_without_index(tmp_path):
    fixture(tmp_path, {"public/assets/data/synthetic.json": "{}"})
    output = tmp_path / "pilot-data/github-source/rejected"
    with pytest.raises(ValueError, match="require the reviewed scientific index"):
        module.prepare(output, root=tmp_path)
    assert not output.exists()


@pytest.mark.parametrize("name", [".git/config", "backend/.env", "backend/data/kernel.bsp",
                                  "backend/cache.sqlite3-wal", "backend/cache.db-shm", "backend/.ENV",
                                  "frontend/node_modules/x.js",
                                  "public/assets/moon/source/raw.txt", "backend/bin/file.dll",
                                  "docs/product-decisions.md", "docs/release/provider-permission-drafts.md",
                                  "../sibling.txt", "C:/outside.txt", "README.md."])
def test_disallowed_manifest_entries_fail_before_export(tmp_path, name):
    fixture(tmp_path)
    (tmp_path / module.MANIFEST).write_text(json.dumps({"schema_version": 1, "files": [name]}))
    output = tmp_path / "pilot-data/github-source/rejected"
    with pytest.raises(ValueError):
        module.prepare(output, root=tmp_path)
    assert not output.exists()


def test_project_manifest_includes_referenced_typescript_config():
    manifest = json.loads((ROOT / module.MANIFEST).read_text(encoding="utf-8-sig"))
    config = json.loads((ROOT / "frontend/tsconfig.json").read_text(encoding="utf-8-sig"))
    for reference in config["references"]:
        name = "frontend/" + reference["path"].removeprefix("./")
        assert name in manifest["files"]


@pytest.mark.parametrize("text, rule", [
    ("gh" + "p_" + "a" * 36, "github-token"),
    ("-----BEGIN " + "PRIVATE KEY-----", "private-key"),
    ("https://" + "synthetic:password@example.invalid", "credential-url"),
    ("C:" + "\\Users\\synthetic-owner\\private", "personal-windows-path"),
])
def test_findings_never_echo_secret_values_or_write_snapshot(tmp_path, text, rule):
    fixture(tmp_path, {"backend/app/suspect.py": text})
    output = tmp_path / "pilot-data/github-source/rejected"
    with pytest.raises(ValueError) as caught:
        module.prepare(output, root=tmp_path)
    assert rule in str(caught.value)
    assert text not in str(caught.value)
    assert not output.exists()


def test_size_limit_and_duplicate_manifest_rejected(tmp_path, monkeypatch):
    fixture(tmp_path)
    monkeypatch.setattr(module, "MAX_FILE_BYTES", 2)
    with pytest.raises(ValueError, match="size budget"):
        module.prepare(tmp_path / "pilot-data/github-source/rejected", root=tmp_path)
    (tmp_path / module.MANIFEST).write_text(json.dumps({"schema_version": 1, "files": ["README.md", "readme.md"]}))
    with pytest.raises(ValueError, match="unique"):
        module.prepare(tmp_path / "pilot-data/github-source/rejected", root=tmp_path)


def test_reparse_input_rejected_without_reading_target(tmp_path, monkeypatch):
    fixture(tmp_path)
    file = tmp_path / "README.md"
    original = Path.lstat
    def reparse(path):
        result = original(path)
        return SimpleNamespace(st_mode=result.st_mode, st_file_attributes=0x400) if path == file else result
    monkeypatch.setattr(Path, "lstat", reparse)
    with pytest.raises(ValueError, match="Linked/reparse"):
        module.prepare(tmp_path / "pilot-data/github-source/rejected", root=tmp_path)


def test_output_must_stay_inside_project(tmp_path):
    fixture(tmp_path)
    with pytest.raises(ValueError, match="NEW directory"):
        module.prepare(tmp_path / "elsewhere", root=tmp_path)


def test_only_exact_reviewed_fixture_line_is_exempted(tmp_path):
    line = 'synthetic = "https://' + 'user:secret@example.invalid/"'
    name = "backend/tests/test_fixture.py"
    fixture(tmp_path, {name: line + "\n"})
    path = tmp_path / module.MANIFEST
    manifest = json.loads(path.read_text())
    manifest["fixture_exceptions"] = [{"path": name, "rule": "credential-url",
        "line_sha256": hashlib.sha256(line.encode()).hexdigest(),
        "reason": "Synthetic URL credential-rejection test, not a real account."}]
    path.write_text(json.dumps(manifest))
    report = module.prepare(tmp_path / "pilot-data/github-source/allowed", root=tmp_path)
    assert report["reviewed_test_fixture_findings"] == 1
    (tmp_path / name).write_text(line.replace("secret", "changed"))
    with pytest.raises(ValueError, match="findings"):
        module.prepare(tmp_path / "pilot-data/github-source/changed", root=tmp_path)
    (tmp_path / name).write_text("# fixture removed\n")
    with pytest.raises(ValueError, match="Stale"):
        module.prepare(tmp_path / "pilot-data/github-source/stale", root=tmp_path)
