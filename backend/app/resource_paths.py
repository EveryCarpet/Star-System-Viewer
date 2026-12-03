"""Read-only assets live in the bundle; private data never does."""
from pathlib import Path
import sys


def resource_root() -> Path:
    # PyInstaller sets _MEIPASS to the one-folder build's _internal directory.
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parents[2]
