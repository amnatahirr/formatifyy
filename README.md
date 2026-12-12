# Formatify — FYP Report Formatting & Checking System

Formatify checks and formats Final Year Project (FYP) reports. A student uploads a
`.docx`/`.pdf` report, and the system checks it against the university template
(fonts, margins, headings, cover page, table of contents, captions), finds missing
sections, grammar issues, plagiarism, image ethics and relevance, and exports a
correctly formatted document. Supervisors and admins manage groups, deadlines,
milestones, templates and submissions.

| Part | Technology | Folder |
|---|---|---|
| Backend API | Python 3.11, FastAPI, SQLite | [`backend/`](backend/) |
| App (client) | Flutter (Android + macOS) | [`frontend/`](frontend/) |
| ML models & training code | PyTorch, Transformers, XGBoost, scikit-learn | [`brain/ml/`](brain/ml/) |
| Database schema + seed data | SQLite SQL script | [`database/schema_and_seed.sql`](database/schema_and_seed.sql) |

## Quick start (5 steps)

```bash
./setup_backend.sh            # 1. one-time: install Python packages   (Windows: setup_backend.bat)
./run_backend.sh              # 2. start the server on port 8000       (Windows: run_backend.bat)
```
3. Open `http://localhost:8000/docs` — the API page must load.
4. Install the app from `executable/` (`Formatify.apk` on Android, `Formatify-macOS.zip` on Mac),
   or run it from source: `cd frontend && flutter run --dart-define=SERVER_IP=<server IP>`.
5. Log in with organization code **`COMSATS-LHR`** and a demo account from [CREDENTIALS.md](CREDENTIALS.md).

Full step-by-step instructions, troubleshooting and optional features:
**[SETUP_GUIDE.md](SETUP_GUIDE.md)**.

## Submission contents

| Item | Where |
|---|---|
| Complete source code | `backend/`, `frontend/`, `brain/ml/` |
| Executable | `executable/` (built with `./build_app.sh <SERVER_IP>`) |
| SQL script — schema + seed data | `database/schema_and_seed.sql` |
| Setup guide / demo logins | `SETUP_GUIDE.md`, `CREDENTIALS.md` |

## Helper scripts

| Script | What it does |
|---|---|
| `setup_backend.sh` / `.bat` | Creates `backend/.venv`, installs `requirements.txt`, creates `backend/.env` |
| `run_backend.sh` / `.bat` | Starts the API server and prints the IP other devices should use |
| `build_app.sh <IP>` | Builds `executable/Formatify.apk` and the macOS app pointing at that server IP |
| `make_submission.sh` | Builds the clean `submission/Formatify_FYP.zip` (no secrets, no real user data) |
