@echo off
setlocal
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
  echo Python 3.11 or newer must be installed for this source-mode prototype.
  python -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements-desktop.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install --no-deps -e .
if errorlevel 1 goto failed
echo Desktop dependencies are ready. Double-click Start-SSV-Desktop.cmd.
echo This did not download astronomy data or install WebView2.
pause
exit /b 0
:failed
echo Setup failed. Keep this message for diagnosis; no data was reset.
pause
exit /b 1
