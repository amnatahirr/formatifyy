# Formatify — Setup Guide

This guide takes a new computer from zero to a running system. Two parts must run:

1. **Backend server** (Python) — does all checking/formatting, stores data in SQLite.
2. **App** (Flutter) — the user interface; connects to the server over Wi-Fi/LAN.

Both can run on the same laptop. A phone running the APK must be on the **same
Wi-Fi network** as the laptop running the server.

---

## 1. Requirements

| Software | Version | Needed for |
|---|---|---|
| Python | **3.11** (exactly 3.11.x recommended) | Backend — [python.org/downloads](https://www.python.org/downloads/) |
| Internet (first run only) | — | Downloads Python packages and pretrained AI models (CLIP, BLIP, MiniLM, ~2 GB) |
| Disk space | ~6 GB free | Python packages (PyTorch) + model cache |
| Flutter SDK | 3.35+ (Dart 3.9) | *Only* to run/build the app from source — not needed if you use the APK |
| Tesseract OCR | any | *Optional* — OCR of scanned pages (`brew install tesseract`) |

---

## 2. Backend setup

### macOS / Linux
```bash
cd Formatify_FYP
./setup_backend.sh        # one time, 5–15 min
./run_backend.sh          # every time you want to use the system
```

### Windows
Double-click `setup_backend.bat` (one time), then `run_backend.bat`.

### What the scripts do
* create a private Python environment in `backend/.venv`
* install everything in `backend/requirements.txt`
* copy `backend/.env.example` → `backend/.env` (only if `.env` doesn't exist)
* generate a random `FORMATIFY_ENC_KEY` in `.env` if it is empty — the server cannot start without it
  (`backend/scripts/ensure_env.py`; existing values are never changed)
* start `uvicorn main:app --host 0.0.0.0 --port 8000` inside `backend/`

### Check it works
Open **http://localhost:8000/docs** — the interactive API documentation must load.
The terminal also prints the address other devices should use, e.g.
`Other devices: http://192.168.1.5:8000`.

### Manual commands (same thing, without the scripts)
```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate                # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/ensure_env.py             # creates .env + generates FORMATIFY_ENC_KEY
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

---

## 3. Database

The project uses **SQLite** — no database server to install. The file is
`backend/formatify.db`.

* **Automatic (recommended):** on first start the backend creates all tables and
  the seed data itself. Nothing to do.
* **Manual / for inspection:** the full schema and seed data are in
  [`database/schema_and_seed.sql`](database/schema_and_seed.sql) (39 tables). To build the
  database from it:
  ```bash
  cd backend
  sqlite3 formatify.db < ../database/schema_and_seed.sql
  ```
  It can also be opened in *DB Browser for SQLite* to view the schema.

Seed data: 1 organization (`COMSATS-LHR`), 1 university, 4 departments,
13 admin settings, 1 supervisor record and 3 demo users — see
[CREDENTIALS.md](CREDENTIALS.md).

To start over with a clean database, stop the server, delete `backend/formatify.db`
and start the server again.

---

## 4. The app

### Option A — Installable app (no Flutter needed)
* **Android:** copy `executable/Formatify.apk` to the phone and install it
  (allow "Install unknown apps").
* **macOS:** unzip `executable/Formatify-macOS.zip`, right-click the app → *Open*.

The app connects to the server address it was built with — see
`executable/SERVER_ADDRESS.txt`. If your server runs on a different IP, rebuild it
(Option C).

### Option B — Run from source
```bash
cd frontend
flutter pub get
flutter run --dart-define=SERVER_IP=192.168.1.5        # IP printed by run_backend.sh
```
Use `--dart-define=SERVER_IP=127.0.0.1` when the app and the server run on the
same Mac.

### Option C — Build a new executable for your server IP
```bash
./build_app.sh 192.168.1.5          # APK + macOS app → executable/
./build_app.sh 192.168.1.5 apk      # Android only
```

---

## 5. Log in
1. Start the backend (`./run_backend.sh`).
2. Open the app, enter organization code **`COMSATS-LHR`**.
3. Log in as admin, student or supervisor — see [CREDENTIALS.md](CREDENTIALS.md).

---

## 6. Optional configuration — `backend/.env`

No IP address is set in the backend `.env` — the server listens on all network
addresses (`--host 0.0.0.0`). The IP is set only in the **app** (`SERVER_IP`, section 4).

The system runs with the defaults from `.env.example`. `FORMATIFY_ENC_KEY` is
required and is generated automatically. These keys enable extra features:

| Setting | Enables | Without it |
|---|---|---|
| `ANTHROPIC_API_KEY` | Claude-based checks (paragraph relevance fallback, AI-assisted analysis) | Those checks are skipped / use local models |
| `GEMINI_API_KEY` | Gemini adapter | Not used |
| `SMTP_*` (Gmail + App Password) | Email notifications, invites, reminders | Emails are not sent; app still works |
| `JWT_SECRET`, `SUPER_ADMIN_KEY` | Security keys | Defaults from `.env.example` are used — change them for real use |
| `GROQ_API_KEY` | Voice → template feature | Voice templates show "not configured" |
| `GOOGLE_*`, `API_URL` | Google Drive sync | Drive sync unavailable |
| `PLAGIARISM_*` | Plagiarism against a corpus of previous reports | Corpus check finds nothing (see `backend/plagiarism/fyp_reports_raw/README.md`) |

### Grammar model (≈950 MB)
The fine-tuned grammar model `brain/ml/models/t5_grammar_v3/` is too large for the
main zip. Download it from: **`https://drive.google.com/drive/folders/1NxSXcSNYwVHhuOIdctoVG-LTJfBUNdiJ?usp=sharing`** and place the folder at
`brain/ml/models/t5_grammar_v3/`. Without it, the grammar tab still runs spell-checking.

### Translation (optional, offline)
```bash
cd backend && .venv/bin/python scripts/install_models.py
```

---

## 7. Folder structure
```
Formatify_FYP/
├── README.md, SETUP_GUIDE.md, CREDENTIALS.md
├── setup_backend.sh/.bat, run_backend.sh/.bat, build_app.sh, make_submission.sh
├── database/schema_and_seed.sql     ← SQL schema + seed data
├── executable/                      ← APK / macOS app
├── backend/                         ← FastAPI server (see backend/README.md)
├── frontend/                        ← Flutter app source
└── brain/ml/                        ← ML training code + trained models (see brain/ml/README.md)
```

---

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| `python3.11: command not found` | Install Python 3.11 from python.org, then run the setup script again |
| App shows network / connection error | Server must be running; phone and laptop on the same Wi-Fi; app built with the IP shown by `run_backend.sh`; allow Python through the Mac/Windows firewall |
| `Address already in use` (port 8000) | Another server is running — close it, or `PORT=9000 ./run_backend.sh` and build the app with `SERVER_PORT=9000 ./build_app.sh <IP>` |
| First analysis is slow | Pretrained models download on first use (needs internet once) |
| Login says organization not found | Use code `COMSATS-LHR`; if the DB was deleted, restart the server to re-seed |
| `pip install` fails on torch | Make sure it is Python 3.11 (64-bit), then `pip install --upgrade pip` and retry |
| `RuntimeError: FORMATIFY_ENC_KEY is not set` | Run `./run_backend.sh` (it generates the key), or `python backend/scripts/ensure_env.py` |
