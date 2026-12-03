from email.message import Message
import hashlib
import json
from pathlib import Path, PurePosixPath
from types import SimpleNamespace

import pytest

from app import windows_release_notices as audit
from app.release_notices import write_inventory

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def build_fixture(tmp_path):
    root = tmp_path
    site = root / "backend/.venv/Lib/site-packages"
    site.mkdir(parents=True)
    source = site / "fixture.py"
    source.write_text("answer = 42\n", encoding="utf-8")
    native = site / "fixture.pyd"
    native.write_bytes(b"MZ synthetic native fixture; never executed")
    folder = root / "pilot-data/build/dist/Star-System-Viewer"
    (folder / "_internal").mkdir(parents=True)
    executable = folder / "Star-System-Viewer.exe"
    executable.write_bytes(b"MZ synthetic EXE fixture; reader is injected")
    (folder / "_internal/fixture.pyd").write_bytes(native.read_bytes())
    work = root / "pilot-data/build/work/Star-System-Viewer"
    work.mkdir(parents=True)
    pyz_rows = [("fixture", str(source), "PYMODULE")]
    collect_rows = [
        ("Star-System-Viewer.exe", str(executable), "EXECUTABLE"),
        ("fixture.pyd", str(native), "EXTENSION"),
    ]
    (work / "PYZ-00.toc").write_text(repr(("unused.pyz", pyz_rows)), encoding="utf-8")
    (work / "COLLECT-00.toc").write_text(repr((collect_rows,)), encoding="utf-8")
    fields = Message()
    fields["Name"] = "fixture-package"
    distribution = SimpleNamespace(
        metadata=fields, version="1.0", files=[PurePosixPath("fixture.py"), PurePosixPath("fixture.pyd")],
        locate_file=lambda name: site / name,
    )
    notices = {"python/fixture-package/LICENSE": b"Original fixture notice",
               "runtime/python/LICENSE.txt": b"Original runtime fixture notice",
               "python/unused/LICENSE": b"Not bundled"}

    def record(path):
        raw = notices[path]
        return {"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

    report = {
        "python_runtime_notice": record("runtime/python/LICENSE.txt"),
        "python_packages": [
            {"name": "fixture-package", "version": "1.0",
             "notice_files": [record("python/fixture-package/LICENSE")]},
            {"name": "unused", "version": "9", "notice_files": [record("python/unused/LICENSE")]},
        ], "issues": [],
    }
    write_inventory(folder / "build-environment-notices", report, notices)
    wheel_review = root / "third_party/native-wheels/provenance.json"
    wheel_review.parent.mkdir(parents=True)
    wheel_review.write_text(json.dumps({"schema_version": 1, "receipts": []}))
    frozen = SimpleNamespace(toc={"fixture": (0, 0, 1)},
                             extract=lambda name: compile("answer = 42\n", "stripped.py", "exec"))
    reader = lambda path: (frozen, ["PYZ.pyz", "desktop-entry"])
    return SimpleNamespace(root=root, site=site, source=source, folder=folder, work=work,
                           distribution=distribution, frozen=frozen, reader=reader)


def run(fixture):
    return audit.audit_bundle(fixture.root, fixture.folder, fixture.work,
                              distributions=[fixture.distribution], reader=fixture.reader)


def test_artifact_membership_source_comparison_and_notice_subset(build_fixture):
    report, files = run(build_fixture)
    assert report["python_module_count"] == report["verified_dependency_module_count"] == 1
    assert report["native_file_count"] == 2
    assert report["python_packages"][0]["modules"] == 1
    assert report["python_packages"][0]["native_files"] == 1
    assert "python/unused/LICENSE" not in files
    assert report["environment_only_packages"] == ["unused"]
    assert report["status"] == "needs_review" and report["release_authorized"] is False
    assert all(str(build_fixture.root) not in json.dumps(item) for item in report["collected_files"])


def test_runtime_ledger_is_bound_to_actual_manifest_without_reading_external_source(build_fixture):
    import ast
    f = build_fixture
    dll = f.folder / "_internal/ucrtbase.dll"
    dll.write_bytes(b"synthetic DLL, injected metadata reader")
    manifest = f.work / "COLLECT-00.toc"
    rows = ast.literal_eval(manifest.read_text())[0]
    rows.append(("ucrtbase.dll", "C:/nonexistent/private/libheif/libheif/bin/ucrtbase.dll", "BINARY"))
    manifest.write_text(repr((rows,)))
    inspected = []
    def read_metadata(path):
        inspected.append(path)
        return {"file_version": "10.0.26100.4654", "architecture": "x64", "machine": "0x8664"}
    report, notices = audit.audit_bundle(f.root, f.folder, f.work,
        distributions=[f.distribution], reader=f.reader, runtime_metadata_reader=read_metadata)
    runtime = report["microsoft_runtime_review"]
    assert inspected == [dll]
    assert runtime["candidate_count"] == 1
    row = runtime["files"][0]
    assert row["sha256"] == hashlib.sha256(dll.read_bytes()).hexdigest()
    assert row["recorded_source_category"] == "unreviewed-libheif-tools-recorded"
    assert row["redistribution_status"] == "needs_review"
    assert row["official_archive_match_verified"] is False
    assert "C:/nonexistent" not in json.dumps(report)
    assert any(item["scope"] == "microsoft-runtime" for item in report["issues"])
    assert notices["runtime/python/LICENSE.txt"] == b"Original runtime fixture notice"
    assert report["verified_dependency_module_count"] == 1


def test_no_runtime_candidates_does_not_claim_release_clearance(build_fixture):
    report, _ = run(build_fixture)
    assert report["microsoft_runtime_review"]["candidate_count"] == 0
    assert report["microsoft_runtime_review"]["release_authorized"] is False
    assert report["status"] == "needs_review"
    assert report["native_wheel_review"]["pypi_matched_native_files"] == 0
    assert report["native_wheel_review"]["release_authorized"] is False


@pytest.mark.parametrize("damage", [None, "source", "provenance", "directory"])
def test_project_local_runtime_is_verified_not_misclassified_as_ssv(build_fixture, damage):
    import ast
    from app.windows_release_runtime import runtime_context
    f = build_fixture
    runtime = f.root / "pilot-data/release-env/runtime/tools"
    raw_files = {"python.exe": b"synthetic executable", "python314.dll": b"synthetic runtime DLL",
                 "Lib/runtime_fixture.py": b"answer = 42\n"}
    for name, raw in raw_files.items():
        path = runtime / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    provenance = f.root / "third_party/python/runtime.json"
    provenance.parent.mkdir(parents=True)
    provenance.write_text(json.dumps({
        "schema_version": 1, "component": "CPython", "architecture": "x64", "version": "3.14.10",
        "files": {name: {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()} for name, raw in raw_files.items()},
        "file_count": len(raw_files), "expanded_bytes": sum(map(len, raw_files.values())),
        "archive_url": "https://example.invalid/synthetic", "archive_sha256": "a" * 64,
    }))
    context = runtime_context(f.root, runtime, provenance.relative_to(f.root).as_posix())
    env_path = f.folder / "build-environment-notices/inventory.json"
    env = json.loads(env_path.read_text())
    env["build_inputs"] = {"runtime": context, "python_version": "3.14.10"}
    if damage == "directory":
        env["build_inputs"]["runtime"]["directory"] = "backend"
    env_path.write_text(json.dumps(env))
    collect = f.work / "COLLECT-00.toc"
    rows = ast.literal_eval(collect.read_text())[0]
    rows.append(("python314.dll", str(runtime / "python314.dll"), "BINARY"))
    collect.write_text(repr((rows,)))
    (f.folder / "_internal/python314.dll").write_bytes(raw_files["python314.dll"])
    pyz = f.work / "PYZ-00.toc"
    rows = ast.literal_eval(pyz.read_text())[1]
    rows.append(("runtime_fixture", str(runtime / "Lib/runtime_fixture.py"), "PYMODULE"))
    pyz.write_text(repr(("unused.pyz", rows)))
    f.frozen.toc["runtime_fixture"] = (0, 0, 1)
    if damage == "source":
        (runtime / "Lib/runtime_fixture.py").write_bytes(b"answer = 99\n")
    elif damage == "provenance":
        provenance.write_text(provenance.read_text() + " ")
    if damage:
        with pytest.raises(ValueError, match="runtime|Runtime|provenance"):
            run(f)
    else:
        report, _ = run(f)
        assert report["upstream_python_runtime"]["verified_runtime_modules"] == 1
        assert report["upstream_python_runtime"]["verified_native_files"] == 1
        assert report["verified_dependency_module_count"] == 1
        row = next(row for row in report["modules"] if row["module"] == "runtime_fixture")
        assert row["owner"] == "python-runtime-recorded"


def test_audit_uses_recorded_isolated_site_instead_of_working_environment(build_fixture):
    import ast
    f = build_fixture
    site = f.root / "pilot-data/release-env/isolated/Lib/site-packages"
    site.parent.mkdir(parents=True)
    f.site.rename(site)
    f.distribution.locate_file = lambda name: site / name
    for filename, slot in (("PYZ-00.toc", 1), ("COLLECT-00.toc", 0)):
        path = f.work / filename
        rows = ast.literal_eval(path.read_text())[slot]
        rows = [(name, source.replace(str(f.site), str(site)), kind) for name, source, kind in rows]
        path.write_text(repr(("unused.pyz", rows) if slot == 1 else (rows,)))
    env_path = f.folder / "build-environment-notices/inventory.json"
    env = json.loads(env_path.read_text())
    env["build_inputs"] = {"site_packages": site.relative_to(f.root).as_posix()}
    env_path.write_text(json.dumps(env))
    report, _ = run(f)
    assert report["verified_dependency_module_count"] == 1


def test_missing_native_receipt_index_does_not_silently_skip_review(build_fixture):
    (build_fixture.root / "third_party/native-wheels/provenance.json").unlink()
    with pytest.raises(FileNotFoundError):
        run(build_fixture)


@pytest.mark.parametrize("damage", [None, "binary_hash", "notice_hash", "version", "membership"])
def test_artifact_audit_binds_native_wheel_evidence(build_fixture, damage):
    f = build_fixture
    notice = b"Original fixture notice"
    receipt = {
        "schema_version": 1, "package": "fixture-package", "version": "1.0",
        "wheel_sha256": "a" * 64,
        "native_files": [{"path": "_internal/fixture.pyd", "bytes": (f.folder / "_internal/fixture.pyd").stat().st_size,
                          "sha256": hashlib.sha256((f.folder / "_internal/fixture.pyd").read_bytes()).hexdigest()}],
        "notice_files": [{"path": "python/fixture-package/LICENSE", "bytes": len(notice),
                          "sha256": hashlib.sha256(notice).hexdigest()}],
    }
    if damage == "binary_hash":
        receipt["native_files"][0]["sha256"] = "0" * 64
    elif damage == "notice_hash":
        receipt["notice_files"][0]["sha256"] = "0" * 64
    elif damage == "version":
        receipt["version"] = "2.0"
    elif damage == "membership":
        receipt["native_files"] = []
    (f.root / "third_party/native-wheels/provenance.json").write_text(
        json.dumps({"schema_version": 1, "receipts": [receipt]}))
    if damage:
        with pytest.raises(ValueError, match="review|wheel"):
            run(f)
    else:
        report, files = run(f)
        assert report["native_wheel_review"]["pypi_matched_native_files"] == 1
        assert report["native_wheel_review"]["release_authorized"] is False
        assert files["python/fixture-package/LICENSE"] == notice


@pytest.mark.parametrize("change", ["module_table", "source", "native", "extra_native", "version", "record"])
def test_drift_and_unowned_inputs_fail_closed(build_fixture, change):
    f = build_fixture
    if change == "module_table":
        f.frozen.toc["unexpected"] = None
    elif change == "source":
        f.source.write_text("answer = 99\n")
    elif change == "native":
        (f.folder / "_internal/fixture.pyd").write_bytes(b"changed")
    elif change == "extra_native":
        (f.folder / "_internal/unexpected.dll").write_bytes(b"extra")
    elif change == "version":
        f.distribution.version = "2"
    else:
        f.distribution.files = []
    with pytest.raises(ValueError):
        run(f)


def test_notice_archive_tampering_fails(build_fixture):
    archive = build_fixture.folder / "build-environment-notices/notice-texts.zip"
    archive.write_bytes(archive.read_bytes() + b"tamper")
    with pytest.raises(ValueError, match="archive changed"):
        run(build_fixture)


@pytest.mark.parametrize("name", ["../outside.dll", "/outside.dll", "C:/outside.dll", "safe:stream"])
def test_manifest_paths_never_escape_root(tmp_path, name):
    with pytest.raises(ValueError):
        audit.relative_file(tmp_path, name)


def test_duplicate_manifest_destinations_are_rejected(build_fixture):
    f = build_fixture
    rows = [("fixture", str(f.source), "PYMODULE"), ("FIXTURE", str(f.source), "PYMODULE")]
    (f.work / "PYZ-00.toc").write_text(repr(("unused", rows)))
    with pytest.raises(ValueError, match="Duplicate"):
        run(f)


def test_manifest_is_literal_data_not_code(build_fixture):
    f = build_fixture
    (f.work / "PYZ-00.toc").write_text("__import__('os').system('should never run')")
    with pytest.raises(ValueError):
        run(f)


def test_normalized_code_keeps_actual_behavior_and_nested_constants():
    a = compile("def value():\n    return 42\n", "/first/path.py", "exec")
    b = compile("def value():\n    return 42\n", "/second/path.py", "exec")
    c = compile("def value():\n    return 43\n", "/first/path.py", "exec")
    assert audit.normalized_code(a) == audit.normalized_code(b)
    assert audit.normalized_code(a) != audit.normalized_code(c)


@pytest.mark.parametrize("valid", [True, False])
def test_namespace_sentinel_requires_actual_namespace_archive_entry(build_fixture, valid):
    f = build_fixture
    rows = [("fixture", str(f.source), "PYMODULE"), ("fixture.namespace", "-", "PYMODULE")]
    (f.work / "PYZ-00.toc").write_text(repr(("unused", rows)))
    f.frozen.toc["fixture.namespace"] = (3 if valid else 0, 0, 0)
    if valid:
        report, _ = run(f)
        assert report["namespace_count"] == 1
        assert report["verified_dependency_module_count"] == 1
        assert not any(item["scope"] == "fixture.namespace" for item in report["issues"])
    else:
        with pytest.raises(ValueError, match="source record"):
            run(f)


def test_proxy_notice_is_original_and_version_source_bound(tmp_path):
    import shutil
    original = ROOT / "third_party/proxy_tools/0.1.0"
    target = tmp_path / "third_party/proxy_tools/0.1.0"
    shutil.copytree(original, target)
    provenance = json.loads((target / "provenance.json").read_text())
    assert provenance["metadata_license"] == "MIT"
    assert provenance["source_header_license"] == "BSD"
    # Test transformations without depending on an installed desktop environment.
    site = tmp_path / "site"
    (site / "proxy_tools").mkdir(parents=True)
    raw_source = b"synthetic proxy source"
    (site / "proxy_tools/__init__.py").write_bytes(raw_source)
    provenance["source_sha256"] = hashlib.sha256(raw_source).hexdigest()
    (target / "provenance.json").write_text(json.dumps(provenance))
    provenance, files = audit.proxy_supplement(tmp_path, site, "0.1.0")
    raw = files["supplemental/proxy_tools/0.1.0/LICENSE.txt"]
    assert hashlib.sha256(raw).hexdigest() == provenance["notice_sha256"]
    assert b"Armin Ronacher" in raw and b"Jonathan Tushman" in raw
    with pytest.raises(ValueError, match="version review"):
        audit.proxy_supplement(tmp_path, site, "0.2.0")


def test_proxy_supplement_refuses_changed_source(tmp_path):
    import shutil
    source = ROOT / "third_party/proxy_tools/0.1.0"
    destination = tmp_path / "third_party/proxy_tools/0.1.0"
    shutil.copytree(source, destination)
    site = tmp_path / "site"
    (site / "proxy_tools").mkdir(parents=True)
    (site / "proxy_tools/__init__.py").write_text("different version")
    with pytest.raises(ValueError, match="reviewed bytes"):
        audit.proxy_supplement(tmp_path, site, "0.1.0")


def test_bundle_links_are_rejected_without_following_them(tmp_path, monkeypatch):
    path = tmp_path / "linked"
    path.mkdir()
    original = Path.is_symlink
    monkeypatch.setattr(Path, "is_symlink", lambda candidate: candidate == path or original(candidate))
    with pytest.raises(ValueError, match="Linked"):
        audit.native_members(tmp_path)


def test_cli_preserves_prior_evidence(tmp_path, monkeypatch):
    output = tmp_path / "pilot-data/old-evidence"
    output.mkdir(parents=True)
    build = tmp_path / "pilot-data/build"
    build.mkdir()
    monkeypatch.setattr("sys.argv", ["audit", "--root", str(tmp_path), "--build", str(build),
                                    "--output", str(output)])
    with pytest.raises(SystemExit) as result:
        audit.main()
    assert result.value.code == 2


@pytest.mark.parametrize("damage", [None, "binary", "notice", "extra_binary", "version"])
def test_webview2_requires_original_notices_and_exact_binary_set(tmp_path, damage):
    import shutil
    source = ROOT / "third_party/microsoft-webview2/1.0.3856.49"
    target = tmp_path / "third_party/microsoft-webview2/1.0.3856.49"
    shutil.copytree(source, target)
    provenance = json.loads((target / "provenance.json").read_text())
    for item in provenance["notice_files"]:
        assert hashlib.sha256((source / item["path"]).read_bytes()).hexdigest() == item["sha256"]
    folder = tmp_path / "bundle"
    for item in provenance["bundled_files"]:
        raw = ("synthetic DLL " + item["path"]).encode()
        path = folder / item["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        item.update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    if damage == "version":
        provenance["version"] = "unreviewed-version"
    (target / "provenance.json").write_text(json.dumps(provenance))
    if damage == "binary":
        (folder / provenance["bundled_files"][0]["path"]).write_bytes(b"changed")
    elif damage == "notice":
        (target / "NOTICE.txt").write_bytes(b"rewritten")
    elif damage == "extra_binary":
        (folder / "_internal/webview/lib/Microsoft.Web.WebView2.Unreviewed.dll").write_bytes(b"extra")
    if damage:
        with pytest.raises(ValueError, match="WebView2"):
            audit.webview2_supplement(tmp_path, folder)
    else:
        report, files = audit.webview2_supplement(tmp_path, folder)
        assert report["version"] == "1.0.3856.49" and len(files) == 3
