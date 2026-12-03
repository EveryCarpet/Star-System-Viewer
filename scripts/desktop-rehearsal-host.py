"""Test-only native window host; never use a personal desktop/browser profile."""
import argparse
from pathlib import Path
import socket
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.desktop import run_desktop
from app.desktop_runtime import DesktopOptions
import webview

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--profile", type=Path, required=True)
parser.add_argument("--port", type=int, default=8766)
parser.add_argument("--debug-port", type=int, default=9335)
parser.add_argument("--import-cache", type=Path)
args = parser.parse_args()
profile = args.profile.resolve()
if not profile.is_relative_to(ROOT / "pilot-data" / "desktop-rehearsals"):
    raise SystemExit("Use a dedicated pilot-data/desktop-rehearsals subdirectory.")
stop_file = profile / "close-request"
if stop_file.exists():
    raise SystemExit("Remove the previous test's close-request file before a new rehearsal.")

# Test-only CDP access. The normal launcher does not enable remote debugging.
webview.settings["REMOTE_DEBUGGING_PORT"] = args.debug_port
original_connect = socket.socket.connect
def local_connections_only(sock, address):
    if isinstance(address, tuple) and address[0] not in ("127.0.0.1", "::1"):
        raise AssertionError("Desktop backend attempted an external connection.")
    return original_connect(sock, address)
socket.socket.connect = local_connections_only

def close_when_requested(window):
    deadline = time.monotonic() + 240
    while time.monotonic() < deadline and not stop_file.exists():
        time.sleep(0.1)
    window.destroy()

run_desktop(DesktopOptions(profile, args.port, args.import_cache), on_started=close_when_requested)
print("Desktop window and backend closed cleanly.", flush=True)
