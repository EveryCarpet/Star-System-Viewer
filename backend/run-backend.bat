@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  call setup-backend.bat
  if %errorlevel% neq 0 exit /b %errorlevel%
)

rem This is the local owner launcher, never the public deployment command.
set "SSV_PUBLIC_MODE=0"
set "SSV_LOCAL_PORT=8000"
if not "%~1"=="" set "SSV_LOCAL_PORT=%~1"
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port "%SSV_LOCAL_PORT%" --reload
