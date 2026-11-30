#!/usr/bin/env bash
# ---------------------------------------------------------------
#  Formatify — start the backend server (macOS / Linux)
#  Usage:  ./run_backend.sh            (port 8000)
#          PORT=9000 ./run_backend.sh  (custom port)
#  Uses backend/.venv if setup_backend.sh was run, otherwise the
#  system python3.11.
# ---------------------------------------------------------------
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT/backend"
PORT="${PORT:-8000}"

if [ -x ".venv/bin/python" ]; then
  PY=".venv/bin/python"
elif command -v python3.11 >/dev/null 2>&1; then
  PY="python3.11"
else
  echo "ERROR: Python 3.11 not found. Run ./setup_backend.sh first."
  exit 1
fi

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo ">> backend/.env was missing — created it from .env.example."
fi

IP="$(ipconfig getifaddr en0 2>/dev/null || hostname -I 2>/dev/null | awk '{print $1}' || true)"
echo "================================================================"
echo " Formatify backend starting on port $PORT"
echo "   This computer:   http://localhost:$PORT/docs"
[ -n "$IP" ] && echo "   Other devices:   http://$IP:$PORT   (use SERVER_IP=$IP in the app)"
echo " Press Ctrl+C to stop."
echo "================================================================"

exec "$PY" -m uvicorn main:app --host 0.0.0.0 --port "$PORT"
