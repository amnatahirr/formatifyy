#!/usr/bin/env bash
# ---------------------------------------------------------------
#  Formatify — build the installable app (executable)
#
#  Usage:  ./build_app.sh <SERVER_IP> [apk|macos|all]
#     e.g. ./build_app.sh 192.168.1.5          (builds APK + macOS app)
#          ./build_app.sh 192.168.1.5 apk      (Android only)
#
#  SERVER_IP = IP address of the computer that runs the backend.
#  The app talks to http://SERVER_IP:8000, so build it with the IP
#  of the laptop you will demo / run the backend on.
#  (Find it with:  ipconfig getifaddr en0   on macOS)
#
#  Output goes to ./executable/
# ---------------------------------------------------------------
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"

SERVER_IP="$1"
TARGET="${2:-all}"
SERVER_PORT="${SERVER_PORT:-8000}"

if [ -z "$SERVER_IP" ]; then
  DETECTED="$(ipconfig getifaddr en0 2>/dev/null || true)"
  echo "Usage: ./build_app.sh <SERVER_IP> [apk|macos|all]"
  [ -n "$DETECTED" ] && echo "This computer's IP right now is: $DETECTED"
  exit 1
fi

DEFINES=(--dart-define=SERVER_IP="$SERVER_IP" --dart-define=SERVER_PORT="$SERVER_PORT")
mkdir -p "$ROOT/executable"
cd "$ROOT/frontend"
flutter pub get

if [ "$TARGET" = "apk" ] || [ "$TARGET" = "all" ]; then
  echo ">> Building Android APK (server = $SERVER_IP:$SERVER_PORT) ..."
  flutter build apk --release "${DEFINES[@]}"
  cp build/app/outputs/flutter-apk/app-release.apk "$ROOT/executable/Formatify.apk"
  echo ">> executable/Formatify.apk"
fi

if [ "$TARGET" = "macos" ] || [ "$TARGET" = "all" ]; then
  if [ "$(uname)" = "Darwin" ]; then
    echo ">> Building macOS app (server = $SERVER_IP:$SERVER_PORT) ..."
    flutter build macos --release "${DEFINES[@]}"
    APP="$(ls -d build/macos/Build/Products/Release/*.app | head -1)"
    rm -f "$ROOT/executable/Formatify-macOS.zip"
    ditto -c -k --keepParent "$APP" "$ROOT/executable/Formatify-macOS.zip"
    echo ">> executable/Formatify-macOS.zip"
  else
    echo ">> Skipping macOS build (only possible on a Mac)."
  fi
fi

echo "$SERVER_IP:$SERVER_PORT" > "$ROOT/executable/SERVER_ADDRESS.txt"
echo ""
echo "Done. The app(s) in ./executable/ connect to http://$SERVER_IP:$SERVER_PORT"
