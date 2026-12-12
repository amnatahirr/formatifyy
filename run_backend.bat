@echo off
REM ---------------------------------------------------------------
REM  Formatify - start the backend server (Windows)
REM  Usage: double-click, or run  run_backend.bat
REM ---------------------------------------------------------------
cd /d "%~dp0backend"
if "%PORT%"=="" set PORT=8000

if exist ".venv\Scripts\python.exe" (
  set PY=.venv\Scripts\python
) else (
  echo ERROR: backend\.venv not found. Run setup_backend.bat first.
  pause
  exit /b 1
)

REM create .env if missing + generate FORMATIFY_ENC_KEY if empty
%PY% scripts\ensure_env.py

echo ================================================================
echo  Formatify backend starting on port %PORT%
echo    This computer:  http://localhost:%PORT%/docs
echo    Other devices:  http://YOUR-PC-IP:%PORT%   (find IP with: ipconfig)
echo  Press Ctrl+C to stop.
echo ================================================================

%PY% -m uvicorn main:app --host 0.0.0.0 --port %PORT%
pause
