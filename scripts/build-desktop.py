"""Run from the project root; outputs remain ignored and are never published."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.desktop_packaging import main

if __name__ == "__main__":
    main()
