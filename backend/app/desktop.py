"""Windows desktop prototype. No renderer changes or online bootstrap."""
from __future__ import annotations

import argparse
import ctypes
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys
import webbrowser

from .desktop_runtime import (
    DEFAULT_PORT, DesktopOptions, LocalServer, create_desktop_app,
    default_profile, navigation_kind, prepare_profile, reserve_listener,
)


def require_webview_runtime():
    if sys.platform != "win32":
        raise RuntimeError("This desktop prototype is Windows-only. Use the existing browser viewer on other systems.")
    import winreg
    net_ready = False
    for flag in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full",
                                0, winreg.KEY_READ | flag) as handle:
                net_ready |= int(winreg.QueryValueEx(handle, "Release")[0]) >= 394802
        except OSError:
            continue
    if not net_ready:
        raise RuntimeError(".NET Framework 4.6.2 or newer is required for this Windows prototype. "
                           "SSV will not fall back to the obsolete Internet Explorer engine.")
    key = r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for flag in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
            try:
                with winreg.OpenKey(hive, key, 0, winreg.KEY_READ | flag) as handle:
                    major = str(winreg.QueryValueEx(handle, "pv")[0]).split(".")[0]
                    if major.isdigit() and int(major) >= 86:
                        return
            except OSError:
                continue
    raise RuntimeError("Microsoft Edge WebView2 Runtime is required. See docs/desktop-prototype.md. "
                       "SSV will not install it automatically or fall back to Internet Explorer.")


def attach_navigation_guard(window, origin):
    """Called synchronously on the Windows GUI thread before the first navigation."""
    control = window.native.webview

    def starting(sender, args):
        kind = navigation_kind(str(args.Uri), origin)
        if kind != "internal":
            args.Cancel = True
            if kind == "external" and args.IsUserInitiated:
                webbrowser.open(str(args.Uri))

    control.NavigationStarting += starting

    def ready(sender, args):
        if not args.IsSuccess:
            return
        core = control.CoreWebView2
        core.NewWindowRequested -= window.native.browser.on_new_window_request

        def new_window(sender, request):
            request.Handled = True
            url = str(request.Uri)
            kind = navigation_kind(url, origin)
            if kind == "internal":
                core.Navigate(url)
            elif kind == "external" and request.IsUserInitiated:
                webbrowser.open(url)

        core.NewWindowRequested += new_window

    control.CoreWebView2InitializationCompleted += ready


def run_desktop(options: DesktopOptions, *, on_started=None):
    require_webview_runtime()
    try:
        import webview
    except ImportError as exc:
        raise RuntimeError("Desktop dependencies are missing. Run Setup-SSV-Desktop.cmd once.") from exc
    with reserve_listener(options.port) as listener:
        profile = prepare_profile(options)
        handler = RotatingFileHandler(profile / "desktop.log", maxBytes=256_000, backupCount=1, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        logger = logging.getLogger()
        logger.addHandler(handler)
        logger.setLevel(logging.WARNING)
        server = None
        try:
            session = create_desktop_app(profile, options.origin)
            server = LocalServer(session, listener)
            server.start()
            webview.settings["ALLOW_FILE_URLS"] = False
            webview.settings["ALLOW_DOWNLOADS"] = True
            # New-window links navigate through our guard, not directly to the OS.
            webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False
            window = webview.create_window(
                "Star System Viewer | Desktop offline prototype",
                session.launch_url, width=1280, height=800, min_size=(640, 480),
                background_color="#000000",
            )
            window.events.initialized += lambda renderer: renderer == "edgechromium"
            window.events.before_show += lambda: attach_navigation_guard(window, options.origin)
            webview.start(
                func=on_started, args=(window,) if on_started else None,
                gui="edgechromium", debug=False, private_mode=False,
                storage_path=str(profile / "webview"),
            )
        except Exception:
            # Keep the diagnostic in this private profile while its handler is
            # still attached. A windowed executable otherwise loses tracebacks.
            logging.getLogger("ssv.desktop").exception("Desktop startup/runtime failed")
            raise
        finally:
            try:
                if server is not None:
                    server.stop()
            finally:
                logger.removeHandler(handler)
                handler.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, help="Private data folder; defaults to LocalAppData in packaged builds.")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--import-cache", type=Path, help="Verified copy into a NEW desktop cache; never overwrite.")
    args = parser.parse_args()
    try:
        run_desktop(DesktopOptions(args.profile if args.profile is not None else default_profile(),
                                   args.port, args.import_cache))
    except Exception as exc:
        message = f"SSV could not start:\n\n{exc}\n\nYour existing cache and saved places have not been reset."
        if sys.stderr:
            print(message, file=sys.stderr)
        if sys.platform == "win32":
            ctypes.windll.user32.MessageBoxW(None, message, "Star System Viewer", 0x10)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
