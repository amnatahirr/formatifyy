@echo off
REM ---------------------------------------------------------------
REM  Formatify - one-time backend setup (Windows)
REM  Usage: double-click, or run  setup_backend.bat
REM ---------------------------------------------------------------
cd /d "%~dp0backend"

where py >nul 2>nul
if %errorlevel%==0 (
  set PY=py -3.11
) else (
  set PY=python
)

%PY% --version
if errorlevel 1 (
  echo ERROR: Python 3.11 is required. Install it from https://www.python.org/downloads/
  pause
  exit /b 1
)

if not exist ".venv" (
  echo ^>^> Creating virtual environment backend\.venv ...
  %PY% -m venv .venv
)

echo ^>^> Installing Python packages - this can take 5-15 minutes ...
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt

if not exist ".env" (
  copy .env.example .env >nul
  echo ^>^> Created backend\.env from .env.example
) else (
  echo ^>^> backend\.env already exists - left unchanged.
)

if not exist "uploads" mkdir uploads
if not exist "outputs" mkdir outputs

echo.
echo Setup complete. Start the server with:  run_backend.bat
pause
