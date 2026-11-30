# backend — FastAPI server of the FYP report checker

Start the server from this folder (system Python 3.11):

```bash
python3.11 -m uvicorn main:app --host 0.0.0.0 --port 8000
```

## Top-level files (app core)

These stay next to `main.py` on purpose: many modules import them by name
(`import database`, `from models import ...`) and the server is started as `main:app`.

| File | Role |
|---|---|
| `main.py` | FastAPI app and most API endpoints |
| `config.py`, `.env.example` | Settings / environment variables |
| `database.py`, `models.py` | SQLite database (`formatify.db`) and data models |
| `auth_jwt.py`, `crypto_utils.py` | Login tokens and encryption helpers |
| `engine.py`, `missing_sections.py` | Analysis engine and missing-section detection |
| `grammar_stream.py`, `issue_utils.py`, `analysis_progress.py` | Streaming grammar results, issue helpers, progress reporting |
| `gemini_adapter.py` | Gemini API adapter |
| `email_service.py`, `submission_mail.py`, `reminders.py` | Emails and reminders |
| `translate_worker.py` | Worker process for offline translation |
| `delete_org_students.py` | Admin maintenance script (run from this folder: `python delete_org_students.py <org_id>`) |

## Folders

| Folder | What it contains |
|---|---|
| `routes/` | API routers (admin, student, supervisor, notifications, translate, …) |
| `services/` | Service helpers (Google Drive, image captions, milestones, …) |
| `functions/` | Analysis checks: formatting, headings, grammar, image ethics, paragraph relevance, plagiarism |
| `docx_tools/` | Reading and editing .docx files |
| `frontmatter/` | Cover page / front-matter detection and generation |
| `template_logic/` | Template extraction and previews |
| `pipeline/` | Document parser → batcher → dispatcher → aggregator |
| `modules/` | Module checkers (core, FYP) |
| `plagiarism/` | Plagiarism detector and corpus index |
| `image_rel_local/` | Local image ↔ heading relevance scorer |
| `vc/` | Document versioning (import, edits, conflicts) |
| `middleware/` | Organization middleware |
| `utils/` | Small shared utilities (file validation) |
| `ml_weights/` | Trained ethics-head weights used by the app |
| `templates/` | .docx templates (cover page, project info) |
| `tests/` | Automated pytest tests: `python3.11 -m pytest tests` |
| `tests_full/` | Larger test suite (see its own README) |
| `manual_checks/` | Scripts you run by hand to try a feature (ethics head, headings on one document, own cover page). Run from this folder, e.g. `python manual_checks/test_headings_doc.py report.docx` |
| `scripts/` | One-off tools: `install_models.py`, `build_corpus.py` (plagiarism corpus), `apply_missing_sections.py` (old patch for main.py). Run from this folder, e.g. `python scripts/build_corpus.py --help` |
| `test_docx/` | Sample documents for trying the app by hand |
| `_archive/` | Old copies and backups, not used by the app |
| `outputs/` | Files exported by the app at runtime |
