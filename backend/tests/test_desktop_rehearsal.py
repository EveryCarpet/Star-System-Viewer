"""Exercise the Windows harness guard without launching any executable."""
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys

import pytest


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only rehearsal")
@pytest.mark.parametrize("port", [8766, 9335])
def test_rehearsal_refuses_occupied_port_before_launch(tmp_path, port):
    # Use the available development shell, matching the native rehearsal. Do not
    # change system execution policy or silently switch to restricted legacy PS.
    shell = shutil.which("pwsh") or str(
        Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    root = Path(__file__).resolve().parents[2]
    script = tmp_path / "scripts/packaged-desktop-rehearsal.ps1"
    script.parent.mkdir()
    shutil.copyfile(root / "scripts/packaged-desktop-rehearsal.ps1", script)
    package = tmp_path / "package"
    package.mkdir()
    # Not an executable: the occupied-port guard must reject before Start-Process.
    (package / "Star-System-Viewer.exe").write_bytes(b"not executable")
    profile = "pilot-data/desktop-rehearsals/test"
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", port))
        except OSError:
            pytest.skip(f"Port {port} is already used by another process")
        listener.listen()
        result = subprocess.run(
            [str(shell), "-NoProfile", "-File", str(script),
             "-Package", "package", "-Profile", profile],
            cwd=tmp_path, capture_output=True, text=True, timeout=20,
        )
    assert result.returncode != 0
    assert "Test ports 8766/9335 are occupied" in result.stderr
    assert "Frozen test PID" not in result.stdout
    assert not (tmp_path / profile).exists()
