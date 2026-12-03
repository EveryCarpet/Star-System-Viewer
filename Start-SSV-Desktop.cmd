@echo off
setlocal
cd /d "%~dp0backend"
if not exist ".venv\Scripts\pythonw.exe" (
  echo Run Setup-SSV-Desktop.cmd once before starting the desktop prototype.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -c "import webview, app.desktop" >nul 2>&1
if errorlevel 1 (
  echo Desktop dependencies are missing or broken. Run Setup-SSV-Desktop.cmd.
  pause
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" -m app.desktop %*
