#!/usr/bin/env bash
# ---------------------------------------------------------------
#  Formatify — one-time backend setup (macOS / Linux)
#  Usage:  ./setup_backend.sh
#  Creates backend/.venv, installs Python packages and makes
#  backend/.env from .env.example (only if .env does not exist).
# ---------------------------------------------------------------
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT/backend"

if command -v python3.11 >/dev/null 2>&1; then
  PY=python3.11
else
  echo "ERROR: Python 3.11 is required but 'python3.11' was not found."
  echo "Install it from https://www.python.org/downloads/ and run this script again."
  exit 1
fi

if [ ! -d ".venv" ]; then
  echo ">> Creating virtual environment (backend/.venv) ..."
  "$PY" -m venv .venv
fi

echo ">> Installing Python packages (this can take 5-15 minutes the first time) ..."
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

# create .env from .env.example if missing + generate FORMATIFY_ENC_KEY if empty
.venv/bin/python scripts/ensure_env.py

mkdir -p uploads outputs

echo ""
echo "Setup complete. Start the server with:  ./run_backend.sh"
