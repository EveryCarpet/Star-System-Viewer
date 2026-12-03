"""PyInstaller entry point; no development harness or debug listener is included."""
from multiprocessing import freeze_support

if __name__ == "__main__":
    freeze_support()
    from app.desktop import main
    raise SystemExit(main())
