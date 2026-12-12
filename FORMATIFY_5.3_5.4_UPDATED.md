## 5.3 Tools and Technologies

The multi-tenant, layered architecture of FORMATIFY consists of a cross-platform Flutter client, an asynchronous FastAPI backend, locally deployed models (grammar, headings, images, paragraph relevance, plagiarism) and a cloud LLM for the checks that are not yet served locally. This section lists the stack of the final implementation.

### Core Development Stack

* **Dart / Flutter (SDK ^3.9):** Single codebase for the Desktop (Windows, macOS, Linux) and Mobile (Android, iOS) client. The client contains no model weights; all AI processing and document modification run on the backend.
* **Flutter packages:** `provider` (state management), `http` (REST calls), `web_socket_channel` (real-time collaboration), `app_links` (deep links such as `formatify://qr-upload`), `mobile_scanner` / `qr_flutter` (QR scan and display), `file_picker`, `image_picker`, `record` (voice commands), `printing`, `open_file_plus`, `share_plus`, `fl_chart` (admin analytics), `flutter_secure_storage` / `shared_preferences` (local storage), and `flutter_local_notifications` (device notifications).
* **Python 3.11:** Main language for the backend, AI integration and document processing.
* **FastAPI + Uvicorn:** Asynchronous REST API served by an ASGI server, so the API stays responsive while heavy analysis runs as background jobs.
* **SQLite:** Relational database (`formatify.db`) holding users, templates, documents, organizations, FYP records and collaboration data. Tenant-specific tables carry an `org_id`.
* **WebSockets:** Real-time member presence and section updates in the collaboration module.

### Artificial Intelligence & Machine Learning

**Large Language Models (cloud)**

* **Claude Haiku 4.5 (Anthropic):** Default LLM (`ANALYSIS_MODEL`) for template formatting checks, paragraph relevance, heading detection (and uncertain heading lines when the local engine is on), and front-matter classification.
* **Gemini 2.5 Flash (Google):** Alternative LLM used when a Gemini key is configured. A custom adapter (`gemini_adapter.py`) keeps the Anthropic message format, so the same agents work with either model.
* **Groq (Whisper + LLM):** Speech-to-text and interpretation of voice template commands.

**Local models**

* **BLIP (Salesforce/blip-image-captioning-base):** Captions used by image ethics and relevance. A separate beam-search decoding mode (beam size 4, no-repeat n-grams, repetition penalty) generates the "Figure N:" caption text, with a post-filter that removes looping or repeated phrases.
* **OpenAI CLIP (clip-vit-base-patch32):** Image features for the ethics classifier and image–text similarity for relevance.
* **Hugging Face Transformers / PyTorch:** Load and run BLIP, CLIP, flan-t5 and the cross-encoder locally, avoiding per-image cloud vision costs and keeping students' figures private.
* **scikit-learn / joblib:** Logistic-regression ethics head trained on CLIP features (stored as `.joblib` weights); also the image-relevance classifier.
* **flan-t5 (fine-tuned, `t5_grammar_v3`) and pyspellchecker:** Local grammar and spelling suggestions. If the model cannot load, grammar falls back to spell-checking only.
* **XGBoost-trained models:** Heading detection (v3 text-and-context model; v2 font-based model). Inference uses a small NumPy tree-walker (`xgb_numpy.py`), which avoids an OpenMP library conflict with PyTorch; training uses the real XGBoost.
* **Paragraph-relevance cross-encoder (`para_rel_v1`):** Fine-tuned local alternative to the LLM paragraph check.
* **Tesseract OCR (pytesseract):** Reads words inside images for the trained image-relevance model.

**Plagiarism Detection**

* **MinHash / LSH (datasketch):** Near-duplicate (copy-paste) detection through shingle matching.
* **Sentence-Transformers (all-MiniLM-L6-v2):** Semantic embeddings of text.
* **FAISS (faiss-cpu):** Fast similarity search against the FYP reference corpus.
* **Google Custom Search (optional):** Web verification stage, disabled by default.

### Document Processing & Formatting Libraries

The LLM only identifies and labels issues; the changes themselves are made by deterministic code.

* **python-docx:** Reading, writing and modifying DOCX files according to template rules.
* **docxtpl:** Template-based DOCX generation (cover and project-details pages).
* **docxcompose:** Merging DOCX documents (front matter, merged collaboration documents).
* **PyMuPDF, pdfplumber, pypdf:** PDF reading pipeline (text in reading order, tables, images).
* **Pillow:** Image handling and formatting.
* **pypandoc (pandoc) and LibreOffice:** LaTeX export and PDF conversion.
* **cryptography (Fernet):** Encryption of saved formatted documents.
* **APScheduler:** Daily deadline and milestone reminder jobs (09:00, Asia/Karachi).
* **Argos Translate and deep-translator:** Translation of the user interface.

### Authentication, Security & Integrations

**Security**

* **JWT (PyJWT, HS256):** Session tokens carrying `user_id`, `org_id`, `role`, `email` and `org_code`, sent as a Bearer token.
* **Password hashing (SHA-256 with a fixed application salt).**
* **Org middleware and role checks:** The tenant is resolved on each request (JWT, organization code or internal key); FYP-only routes are restricted to organizations with the FYP module; administrative and supervisor routes check the role.
* **Super Admin Key:** Platform administration is protected by a secret key (`X-Super-Admin-Key`) from the environment configuration.

**Integrations**

* **Google Drive (google-api-python-client, OAuth 2.0):** Import of files; Google Docs are exported to DOCX.
* **SMTP (smtplib / EmailMessage):** Supervisor and admin credentials, collaboration invitations, submission and decision emails, reminders.
* **QR-based phone upload:** Deep-link and session mechanism that sends documents from a phone to the desktop app, and the formatted result back to the phone.

### Hardware Requirements (Development & Inference)

* **Processor:** At least Intel Core i5 (10th Gen) or AMD Ryzen 5.
* **RAM:** 16 GB recommended to run Flutter tooling, the backend and the local BLIP/CLIP/MiniLM/T5 models together.
* **Graphics:** An NVIDIA CUDA GPU is optional and speeds up local vision and grammar inference (CPU works; grammar takes roughly 1.5 s per sentence on CPU).
* **Internet:** Needed for the cloud LLM (Claude / Gemini), Google Drive, voice commands and online interface translation.

---

## 5.4 Implementation Details

FORMATIFY was developed in sprints following the Agile methodology; each module was built, tested and refined in later sprints. The final system is a multi-tenant academic document quality and formatting platform with role-specific interfaces for students, organization admins, supervisors and a platform super admin.

### System Architecture

* **Presentation Layer:** Flutter application (desktop and mobile) with separate dashboards for students, organization admins, supervisors and the super admin.
* **Application Layer:** FastAPI server (Uvicorn) exposing the REST APIs, with an organization middleware that resolves the tenant on every request and blocks FYP routes for organizations without the FYP module.
* **AI & Analysis Layer:** Analysis agents (grammar, formatting, heading detection, missing sections, paragraph relevance, image ethics, image relevance) plus a separate plagiarism package. Grammar and image analysis run on local models; template formatting, paragraph relevance and heading detection use the cloud LLM by default, with local models selectable through the `ENGINE` setting.
* **Document Processing Layer:** Deterministic services (reformatter, content_fixer, heading_analysis, block_editor, front-matter modules, image, table, caption and list services) that modify a working DOCX copy.
* **Data Layer:** SQLite database with `org_id`-scoped tables; uploaded and working files are stored in the server's uploads directory.

### Multi-Tenancy and Module Gating

Each organization (university or company) has its own plan, enabled modules and branding. The tenant is identified from the JWT claims, an organization code or an internal key, with a default organization as fallback. Two modules exist: **core** (analysis and formatting) and **fyp** (Final Year Project management). Email and username uniqueness are scoped per organization.

### Authentication and Access Control

Users sign up or log in with their organization code. The server compares a salted SHA-256 hash of the password and issues an HS256 JWT. Notification routes require the Bearer token and super admin routes require `X-Super-Admin-Key`; most other routes identify the user by an identifier sent with the request and check the role in the database. The super admin screen opens with five taps on the login-screen logo.

### Document Upload and Processing

Students add documents by uploading DOCX, PDF or TXT, pasting text, importing from Google Drive, or uploading from a phone via QR. Files that are empty, corrupted, wrongly named or password-protected are rejected. Admins and supervisors can also run a freeform analysis without a template.

A parser converts every input into an internal document model of paragraphs (with styles and IDs), tables and images. PDF text lines are merged into proper paragraphs, with tables and images kept in reading order.

### Analysis Pipeline

1. The document is parsed.
2. Front matter is excluded from the checks. For a DOCX with its own cover, checks begin at `content_start`, the first Abstract, Executive Summary, Introduction, Chapter 1 or numbered Heading 1 after the cover and project-details pages.
3. Content is split into batches by page and text density, with overlap to preserve context.
4. The analysis agents and the plagiarism pipeline run in parallel on the batches; grammar runs once over the whole document.
5. An aggregator merges all findings into one analysis report.
6. A formatted DOCX is generated for download.

The analysis runs as a background job with staged progress reporting. The analysis screen also runs heading detection and prepares a DOCX working copy so that fixes refer to stable paragraph IDs.

### AI Analysis Modules

* **Grammar and Formatting:** Grammar, spelling and punctuation are checked locally (spell checker plus fine-tuned flan-t5). Results are suggestions and are never applied automatically. Template compliance (fonts, spacing, alignment, margins, lists) is checked by the LLM; freeform mode applies general academic rules.
* **Heading Detection:** Controlled by the `ENGINE` setting. By default (`ENGINE=api`) the LLM detects headings. With `ENGINE=local`, a locally trained XGBoost model detects headings from the text and its context, and the LLM is asked only about lines below the confidence threshold (default 0.70). A "flat document" check lowers confidence for documents with almost no heading formatting, so more lines go to the LLM. Extra detected headings are shown to the student, who can Keep or Discard them.
* **Paragraph Relevance:** Checks whether a paragraph belongs under its heading. The LLM is used by default; `PARA_REL_ENGINE=local` (or `ENGINE=local`) switches to the fine-tuned cross-encoder, which flags a paragraph as a soft suggestion without proposing another heading.
* **Image Ethics Detection:** A classifier trained on CLIP image features detects sexual and weapon/violence content; keyword rules on the BLIP caption cover further categories. No cloud vision API is used (`ETHICS_ENGINE=keyword` runs the older caption-only engine as a baseline).
* **Image Relevance Detection:** By default, CLIP similarity between the image and its surrounding text and heading is compared with a threshold, together with BLIP captions. With `ENGINE=local`, a trained model that also uses text embeddings and OCR decides.
* **Plagiarism Detection:** Hybrid approach: MinHash/LSH catches near-duplicate text, then MiniLM embeddings with FAISS find semantic matches against the FYP corpus. Quoted or cited sentences are reported but not counted. LLM writing-pattern hints and web verification are optional and off by default.
* **Missing Section Detection:** Template sections are compared with all document headings. Missing ones appear as placeholder headings in the preview and can be inserted with typed or suggested content.
* **Reference Corpus and Model Scripts:** Scripts convert past reports into the plagiarism corpus; training and evaluation scripts for the local models are kept in the repository (`brain/ml`).
* **Engine Setting:** `ENGINE` (`api` default, or `local`) and `PARA_REL_ENGINE` (`claude` or `local`) select local trained models or the LLM for the checks that support both. In the default configuration the LLM handles headings and paragraph relevance, the CLIP threshold handles image relevance, and grammar and image ethics are always local.

### Document Formatting and Fixes

The analysis only identifies and labels issues; the changes are made by deterministic code, which makes formatting reproducible. Students can apply a single fix, all fixes or only style fixes, edit the preview (including images), and export DOCX, PDF or LaTeX. The system also formats images and tables, numbers captions, generates figure caption text with BLIP, validates in-text figure and table references, and generates the Table of Contents, List of Figures and List of Tables.

**Existing cover pages.** When a DOCX has its own cover, detected even without manual page breaks, that cover and any project-details page are not modified, moved or regenerated; a missing project-details page is logged as "info page not present, not generated". The document's own declaration, acknowledgement and list pages are not modified, moved, checked or counted as missing, and dates on the cover are not treated as numbered headings.

**Documents without their own cover.** The organization's cover and project-details pages are added when missing, rendered from the admin templates with the group and branding details.

**Document lists.** Lists are created when the student applies all fixes or requests them, unless the template turns a list off. The TOC is a Word field; the List of Figures and List of Tables are static entries, and page numbers are estimates. For a document with its own cover, only the kinds it does not already have are inserted, directly before `content_start`, never at the start of the document.

**Formatter limits.** Reference formatting is not performed; typed numbers at the start of long lines can be removed; when the cover and body share one Word section, template margins are not applied.

### Student Application

The student dashboard contains Home, New Report, My Reports, Collaboration, Templates, Settings and Notifications, plus FYP tabs when the module is enabled. In New Report the student selects a template, chooses the upload source and proceeds to the analysis screen, which shows staged progress and organizes results into tabs: Review, Grammar, Formatting, Missing Headings, Image Ethics, Image Relevance, Tables, Para Relevance, Plagiarism and Document Lists. Preview drafts are saved automatically, the interface language can be changed, and new notifications are also shown as device notifications.

### FYP Module

When the FYP module is enabled, the admin creates departments, supervisors, deadlines and milestones and can promote semesters. A student requests a supervisor (giving a reason when changing one); the supervisor accepts or rejects with a reason. The supervisor can promote a group (Proposal, FYP-1, FYP-2, Graduated), mark milestones for rework, extend a milestone deadline, discard a group, write meeting notes, comment on paragraphs, review submissions (approve, request revision or reject), and monitor and flag plagiarism. Students view milestones, notes, plagiarism results and a status tracker, and submit the final document with its analysis report. In-app notifications, emails and daily reminder jobs keep both sides informed.

### Version Control and Collaboration Module

Students create or join a project and invite members through an emailed invite code. A base document is split into sections; members commit edits to sections or edit the document (including images), with automatically saved drafts. The module supports commit history, rollback, upload of new versions, merging, manual conflict resolution on a dedicated screen, an activity list, and download of the merged DOCX, which is also added to members' My Reports. A WebSocket connection provides real-time presence and section updates.

### Mobile Companion and QR Upload

A QR-based session lets a student upload a DOCX, PDF or TXT file from a phone to the desktop workflow, and a second QR code lets the formatted document be downloaded on the phone. The mobile companion screen uses these sessions.

### Admin Dashboard Implementation

**Architecture and UI.** The admin dashboard is part of the Flutter app, with pages for Overview, Departments, Users, Template Manager, Analytics, Verify Files and Settings. FYP pages (Supervisor Management, Deadlines, Semester Deadlines, Milestones, Universities) appear when the FYP module is enabled. The backend is configured through environment variables and also provides health, corpus-status and test-email endpoints.

**Template Management.** Admins create, update and delete templates, defining required sections and formatting, image, table and list rules. A template can be extracted from a guideline DOCX, changed by voice command, and previewed as a sample document. Cover and project-details templates and a logo are uploaded here. A reference-settings screen exists in the app, but the backend has no reference formatting.

**User and Supervisor Management.** Admins manage users and departments and add supervisors, whose temporary credentials are emailed through SMTP.

**Super Admin.** The platform super admin creates and manages organizations (plan, modules, active status, internal key) and views administrators, activity and platform statistics. When an organization is created with an admin, the organization code and login credentials are emailed to that admin.
