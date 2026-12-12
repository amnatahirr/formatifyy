"""
Make sure backend/.env exists and has the keys the server cannot start without.

* Creates backend/.env from .env.example if it is missing.
* If FORMATIFY_ENC_KEY is missing or empty, generates a new random key and
  writes it into .env (the server refuses to start without it).
* Never changes a value that is already set.

Run from anywhere:  python backend/scripts/ensure_env.py
(setup_backend.* and run_backend.* call it automatically.)
"""
import base64
import os
import shutil
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
ENV = BACKEND / ".env"
EXAMPLE = BACKEND / ".env.example"


def main() -> None:
    if not ENV.exists():
        shutil.copyfile(EXAMPLE, ENV)
        print(">> Created backend/.env from .env.example")

    lines = ENV.read_text(encoding="utf-8").splitlines()
    has_key = any(
        l.strip().startswith("FORMATIFY_ENC_KEY=") and l.split("=", 1)[1].strip()
        for l in lines
    )
    if has_key:
        return

    # Fernet key format = url-safe base64 of 32 random bytes
    key = base64.urlsafe_b64encode(os.urandom(32)).decode()
    lines = [l for l in lines if not l.strip().startswith("FORMATIFY_ENC_KEY=")]
    lines += ["", "# Generated automatically — encrypts uploaded files. Do not change once data exists.",
              f"FORMATIFY_ENC_KEY={key}"]
    ENV.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(">> Generated FORMATIFY_ENC_KEY in backend/.env")


if __name__ == "__main__":
    main()
