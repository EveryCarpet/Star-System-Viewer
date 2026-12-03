import copy

import pytest

from app.windows_build_policy import (
    absolute_windows_path, controlled_build_environment, verify_controlled_native_sources,
)


def environment(source):
    return controlled_build_environment(
        source, executable="C:/ssv/backend/.venv/Scripts/python.exe",
        base_prefix="C:/runtime/python", output="C:/ssv/pilot-data/desktop-builds/new",
    )


def test_build_path_is_explicit_and_parent_environment_is_untouched():
    source = {"Path": "C:/unrelated/libheif/bin;;.", "SystemRoot": "C:/Windows",
              "pythonpath": "C:/private/imports", "PYTHONHOME": "C:/wrong/python",
              "VIRTUAL_ENV": "C:/old-env", "PYINSTALLER_CONFIG_DIR": "C:/shared",
              "_PYI_APPLICATION_HOME_DIR": "C:/old-bundle", "PYI_LOG_LEVEL": "TRACE",
              "KEEP_ME": "private-value"}
    before = copy.deepcopy(source)
    child, receipt = environment(source)
    assert source == before
    assert child["PATH"].split(";") == [
        r"C:\ssv\backend\.venv\Scripts", r"C:\runtime\python", r"C:\Windows\System32", r"C:\Windows",
    ]
    assert child["PYTHONNOUSERSITE"] == "1"
    assert child["TEMP"] == child["TMP"] == r"C:\ssv\pilot-data\desktop-builds\new\temp"
    assert child["PYINSTALLER_CONFIG_DIR"].endswith(r"new\tool-cache")
    assert not {"PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "_PYI_APPLICATION_HOME_DIR", "PYI_LOG_LEVEL"} & child.keys()
    assert child["KEEP_ME"] == "private-value"
    assert "private-value" not in str(receipt) and "libheif" not in str(receipt)
    assert receipt["inherited_path_used"] is False
    assert receipt["python_isolated_mode"] is True


@pytest.mark.parametrize("path", ["", "Windows", "C:Windows", "//host/share/Windows",
                                  "C:/Windows/../tools", "C:/Windows;C:/tools",
                                  "C:/Users/test/OneDrive/Windows",
                                  "C:/Users/test/OneDrive - Team/Windows"])
def test_invalid_build_roots_fail_closed(path):
    with pytest.raises(ValueError, match="absolute local"):
        absolute_windows_path(path)


def test_missing_systemroot_does_not_fall_back_to_inherited_path():
    with pytest.raises(ValueError):
        environment({"PATH": "C:/unrelated"})


def native(path, owner="unmapped-external", verified=False, kind="BINARY"):
    return {"path": path, "owner": owner, "installed_source_verified": verified, "kind": kind, "native": True}


def check(rows, sources):
    return verify_controlled_native_sources(
        {"collected_files": rows, "native_file_count": len(rows)}, sources, "C:/Windows",
    )


def test_controlled_sources_keep_python_numpy_and_system_ucrt_not_just_names():
    rows = [
        native("Star-System-Viewer.exe", "ssv-or-generated", kind="EXECUTABLE"),
        native("_internal/VCRUNTIME140.dll", "python-runtime-recorded"),
        native("_internal/numpy.libs/msvcp140-hash.dll", "numpy", True),
        native("_internal/ucrtbase.dll"),
    ]
    sources = [
        ("Star-System-Viewer.exe", "C:/ssv/new/app.exe", "EXECUTABLE"),
        ("VCRUNTIME140.dll", "C:/runtime/VCRUNTIME140.dll", "BINARY"),
        ("numpy.libs/msvcp140-hash.dll", "C:/ssv/site/numpy.libs/msvcp140-hash.dll", "BINARY"),
        ("ucrtbase.dll", "c:/WINDOWS/system32/UCRTBASE.DLL", "BINARY"),
    ]
    result = check(rows, sources)
    assert result["native_file_count"] == 4
    assert result["removed_or_replaced_files"] == 0
    assert result["release_authorized"] is False
    assert result["source_categories"]["recorded-system-ucrt"] == 1


@pytest.mark.parametrize("source", [
    "C:/tools/libheif/libheif/bin/ucrtbase.dll",
    "C:/unrelated/Windows/System32/ucrtbase.dll",
    "C:/Windows/System32/subdir/ucrtbase.dll",
    "C:/Windows/System32/../SysWOW64/ucrtbase.dll",
    "C:/SDK/Redist/ucrt/DLLs/x64/ucrtbase.dll",
])
def test_unreviewed_source_is_rejected_even_if_filename_is_ucrtbase(source):
    with pytest.raises(ValueError, match="blocks ZIP"):
        check([native("_internal/ucrtbase.dll")], [("ucrtbase.dll", source, "BINARY")])


@pytest.mark.parametrize("name", ["unexpected.dll", "VCRUNTIME140.dll", "api-ms-win-crt-runtime-l1-1-0.dll"])
def test_system_directory_does_not_automatically_allow_other_libraries(name):
    with pytest.raises(ValueError, match="blocks ZIP"):
        check([native("_internal/" + name)], [(name, "C:/Windows/System32/" + name, "BINARY")])


def test_missing_source_and_count_mismatch_are_rejected():
    with pytest.raises(ValueError, match="missing"):
        check([native("_internal/a.dll")], [])
    with pytest.raises(ValueError, match="count differs"):
        verify_controlled_native_sources({"collected_files": [], "native_file_count": 1}, [], "C:/Windows")

def test_unexpected_native_source_stops_builder_before_zip(tmp_path, monkeypatch):
    from app import desktop_packaging as packaging
    from app import windows_release_notices as audit
    output = tmp_path / "pilot-data/desktop-builds/fixture"
    monkeypatch.setattr(packaging.sys, "platform", "win32")
    monkeypatch.setattr(packaging.metadata, "version", lambda name: packaging.BUILD_TOOLS[name])
    monkeypatch.setattr(packaging, "asset_plan", lambda root: {"assets": {}})
    monkeypatch.setattr(packaging, "read_documents", lambda root: {})
    monkeypatch.setattr(packaging, "verify_documents", lambda *args: None)
    monkeypatch.setattr(packaging, "copy_documents", lambda *args: None)
    monkeypatch.setattr(packaging, "collect_build_notices", lambda *args: None)
    monkeypatch.setattr(packaging, "SKYFIELD_DATA", ())
    monkeypatch.setattr(packaging, "runtime_tls_data", lambda *args: [])
    monkeypatch.setattr(packaging, "verify_runtime_tls_data", lambda *args: None)
    monkeypatch.setattr(packaging.metadata, "distribution", lambda name: None)
    monkeypatch.setattr(packaging, "controlled_build_environment", lambda *args, **kwargs: environment({"SystemRoot": "C:/Windows"}))
    calls = []
    def freeze(command, **kwargs):
        assert command[1:4] == ["-I", "-m", "PyInstaller"]
        assert "libheif" not in kwargs["env"]["PATH"]
        calls.append("freeze")
    monkeypatch.setattr(packaging.subprocess, "run", freeze)
    report = {"collected_files": [native("_internal/unexpected.dll")], "native_file_count": 1}
    monkeypatch.setattr(audit, "audit_bundle", lambda *args: (report, {}))
    monkeypatch.setattr(audit, "read_rows", lambda *args: [("unexpected.dll", "C:/unrelated/unexpected.dll", "BINARY")])
    monkeypatch.setattr(packaging, "write_inventory", lambda *args: calls.append("preserve-audit"))
    def forbid_zip(*args, **kwargs):
        pytest.fail("A failed native-source policy must not create a ZIP")
    monkeypatch.setattr(packaging.shutil, "make_archive", forbid_zip)
    with pytest.raises(ValueError, match="blocks ZIP"):
        packaging.build(tmp_path, output)
    assert calls == ["freeze", "preserve-audit"]
    assert (output / "build-policy.json").exists()
    assert not (output / "build-result.json").exists()

def tls_fixture(tmp_path, payload):
    from types import SimpleNamespace
    def patched_constructor():
        return "codex-rejected-cas.pem"
    directory = tmp_path / "runtime/Lib"
    directory.mkdir(parents=True)
    (directory / "codex-rejected-cas.pem").write_bytes(payload)
    module = SimpleNamespace(__file__=str(directory / "ssl.py"),
                             SSLContext=SimpleNamespace(__new__=patched_constructor))
    return tmp_path / "runtime", module


@pytest.mark.parametrize("label", ["CERTIFICATE", "TRUSTED CERTIFICATE"])
def test_runtime_certificate_bytes_and_trust_markers_are_never_rewritten(tmp_path, label):
    from app.windows_build_policy import runtime_tls_data, verify_runtime_tls_data
    # Synthetic base64 fixture, not a real CA or private key.
    raw = f"-----BEGIN {label}-----\r\nMGZpeHR1cmU=\r\n-----END {label}-----\r\n".encode()
    base, module = tls_fixture(tmp_path, raw)
    assets = runtime_tls_data(base, ssl_module=module)
    assert assets[0]["pem_labels"] == [label]
    assert assets[0]["source"].read_bytes() == raw
    folder = tmp_path / "bundle"
    (folder / "_internal").mkdir(parents=True)
    target = folder / "_internal/codex-rejected-cas.pem"
    target.write_bytes(raw)
    verify_runtime_tls_data(folder, assets)
    target.write_bytes(raw + b" ")
    with pytest.raises(ValueError, match="differs"):
        verify_runtime_tls_data(folder, assets)
    assert assets[0]["redistribution_status"] == "needs_review"


@pytest.mark.parametrize("raw", [
    b"", b"-----BEGIN PRIVATE KEY-----\nMGZpeHR1cmU=\n-----END PRIVATE KEY-----",
    b"unexpected text", b"x" * (128 * 1024 + 1),
    b"-----BEGIN TRUSTED CERTIFICATE-----\nMGZpeHR1cmU=\n-----END CERTIFICATE-----",
], ids=["empty", "private-key", "text", "oversized", "mismatched-labels"])
def test_missing_malformed_or_private_tls_data_is_not_bundled(tmp_path, raw):
    from app.windows_build_policy import runtime_tls_data
    base, module = tls_fixture(tmp_path, raw)
    with pytest.raises(ValueError):
        runtime_tls_data(base, ssl_module=module)


def test_unmodified_runtime_does_not_require_custom_certificate(tmp_path):
    from types import SimpleNamespace
    from app.windows_build_policy import runtime_tls_data
    module = SimpleNamespace(SSLContext=SimpleNamespace(__new__=object.__new__))
    assert runtime_tls_data(tmp_path, ssl_module=module) == []


def test_tls_data_cannot_escape_selected_runtime(tmp_path):
    from app.windows_build_policy import runtime_tls_data
    base, module = tls_fixture(tmp_path, b"irrelevant")
    with pytest.raises(ValueError, match="inside"):
        runtime_tls_data(base / "wrong", ssl_module=module)
