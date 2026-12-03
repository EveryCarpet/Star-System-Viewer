"""Simulated prerequisite failures; never edit the host registry or runtimes."""
from contextlib import contextmanager
import sys
from types import SimpleNamespace

import pytest

from app import desktop
from app.desktop_runtime import DesktopOptions


NET_KEY = r"SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full"
WEBVIEW_KEY = r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"


@pytest.fixture
def registry(monkeypatch):
    values = {}
    reads = []

    @contextmanager
    def open_key(hive, key, reserved, access):
        assert reserved == 0
        assert access in (0x20019 | 0x100, 0x20019 | 0x200)
        view = access & 0x300
        reads.append((hive, key, view))
        handle = (hive, key, view)
        if handle not in values:
            raise FileNotFoundError("Simulated absent prerequisite")
        yield values[handle]

    def query_value(handle, name):
        if name not in handle:
            raise FileNotFoundError("Simulated absent registry value")
        return handle[name], 1

    fake = SimpleNamespace(
        HKEY_LOCAL_MACHINE="machine", HKEY_CURRENT_USER="user",
        KEY_READ=0x20019, KEY_WOW64_32KEY=0x200, KEY_WOW64_64KEY=0x100,
        OpenKey=open_key, QueryValueEx=query_value,
    )
    monkeypatch.setitem(sys.modules, "winreg", fake)
    # Do not mutate global sys.platform, which pytest and other libraries use.
    monkeypatch.setattr(desktop, "sys", SimpleNamespace(platform="win32"))
    return values, reads


@pytest.mark.parametrize("release", [None, 393295, 394801])
def test_missing_or_old_dotnet_rejected_before_webview(registry, release):
    values, reads = registry
    if release is not None:
        values["machine", NET_KEY, 0x200] = {"Release": release}
    values["user", WEBVIEW_KEY, 0x200] = {"pv": "140.0.0.0"}
    with pytest.raises(RuntimeError, match=r"\.NET Framework 4\.6\.2"):
        desktop.require_webview_runtime()
    assert all(key == NET_KEY for _, key, _ in reads)


@pytest.mark.parametrize("version", [None, "", "invalid", "0.0.0.0", "85.0.0.0"])
def test_missing_or_unusable_webview_fails_without_legacy_fallback(registry, version):
    values, _ = registry
    values["machine", NET_KEY, 0x200] = {"Release": 394802}
    if version is not None:
        values["user", WEBVIEW_KEY, 0x200] = {"pv": version}
    with pytest.raises(RuntimeError, match="WebView2 Runtime is required") as error:
        desktop.require_webview_runtime()
    assert "will not install it automatically or fall back to Internet Explorer" in str(error.value)


@pytest.mark.parametrize("hive", ["user", "machine"])
@pytest.mark.parametrize("view", [0x100, 0x200])
def test_supported_runtime_detected_in_both_registry_views(registry, hive, view):
    values, _ = registry
    values["machine", NET_KEY, 0x100] = {"Release": 394802}
    values[hive, WEBVIEW_KEY, view] = {"pv": "140.0.0.0"}
    assert desktop.require_webview_runtime() is None


def test_unsupported_platform_has_actionable_error(monkeypatch):
    monkeypatch.setattr(desktop, "sys", SimpleNamespace(platform="linux"))
    with pytest.raises(RuntimeError, match="Use the existing browser viewer"):
        desktop.require_webview_runtime()


def test_missing_prerequisite_does_not_open_server_or_modify_profile(registry, monkeypatch, tmp_path):
    profile = tmp_path / "existing-profile"
    profile.mkdir()
    sentinel = profile / "owner-data.txt"
    sentinel.write_bytes(b"private test data must survive")

    def forbidden(*args, **kwargs):
        pytest.fail("Startup continued after a missing prerequisite")

    monkeypatch.setattr(desktop, "reserve_listener", forbidden)
    monkeypatch.setattr(desktop, "prepare_profile", forbidden)
    monkeypatch.setattr(desktop, "create_desktop_app", forbidden)
    with pytest.raises(RuntimeError, match=r"\.NET Framework"):
        desktop.run_desktop(DesktopOptions(profile))
    assert list(profile.iterdir()) == [sentinel]
    assert sentinel.read_bytes() == b"private test data must survive"
