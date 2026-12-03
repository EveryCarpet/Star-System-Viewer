@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if %errorlevel% neq 0 (
  echo Python was not found on PATH.
  echo Install Python 3.11 or newer, then run this file again.
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
  if %errorlevel% neq 0 exit /b %errorlevel%
)

".venv\Scripts\python.exe" -m pip install -e ".[test]"
exit /b %errorlevel%
