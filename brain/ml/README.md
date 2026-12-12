# brain/ml — ML code of the FYP report checker

All the training, evaluation and data-preparation code for the app's local models.
Scripts are grouped by **task** (headings, grammar, image ethics) and inside each task by **stage**.

## Folder map

| Folder | What it contains |
|---|---|
| `parsing/` | Step 0: `parse_reports.py` turns the PDF/DOCX/ODT reports into `data/parsed/*.jsonl` (one line per text block). Headings and grammar both start from this output. |
| `headings/labeling/` | `auto_label.py`: rule-based heading labels (H1/H2/H3/Body/Caption), project-level train/val/test split, and the CSV for manual (gold) review. Writes `data/labels/`. |
| `headings/training/` | XGBoost heading models: `train_headings.py` (v1/v2, uses formatting), `train_headings_v3.py` (text + context only), `train_headings_v4.py` (v3 + numbering-strip augmentation). Models go to `models/headings_xgb*.json`. |
| `headings/evaluation/` | Scores on the gold set: `evaluate_headings.py`, `evaluate_headings_v3.py`, `compare_headings.py` (comparison table), `threshold_table_v3.py` (Claude fallback threshold). |
| `grammar/data_prep/` | Builds the grammar data: extract sentences → clean them with LanguageTool → inject synthetic errors (`grammar_noise.py`, shared library) → test sets and training pairs. Also the spell-checker whitelist and the Claude silver-label flow (`prepare_correction_batches.py` → `merge_llm_corrections.py`). |
| `grammar/training/` | `train_t5_grammar.py`: fine-tunes flan-t5-base on the pairs (meant for a Colab GPU). |
| `grammar/evaluation/` | `eval_grammar_baselines.py` (all systems on the same test sets), `show_manual_outputs.py` + `manual_edit_metrics.py` (manual test set, edit-level score), `benchmark_grammar_speed.py`. |
| `ethics/` | Image ethics head (frozen CLIP embeddings → LogisticRegression). `ethics_split.py` is the shared data/dedup/split library; `train_ethics_*.py` are the versions (v5_clean / v6 are the deployed recipes); `evaluate_ethics*.py` and `compare_ethics_versions.py` produce the defense metrics. |
| `ethics/embeddings/` | Compute CLIP embeddings: report images, weapons dataset, medical and outdoor-scene hard negatives, and hard-negative mining. Must run before training. |
| `ethics/checks/` | Small diagnostic scripts: leakage check, photo false alarms, sanity check, threshold diagnosis. |
| `ethics/inspect/` | One-off scripts that look at the raw image/weapons data (counts, file types, class names). |
| `image_rel/` | Image ↔ heading relevance model (own pipeline `s0`…`s6`, inference in `image_relevance_local.py`). |
| `para_rel/` | Paragraph ↔ heading relevance model (own pipeline, inference in `para_relevance_local.py`). |
| `data/` | Input data (parsed reports, labels, grammar sentences, images). Not code. |
| `models/` | Trained models used by the backend. |
| `results/` | Metrics, tables and plots. |

`manual_outputs_*.csv` in this folder are outputs of `grammar/evaluation/show_manual_outputs.py` for the different grammar model versions.

## How to run

Use the ML environment: `/Users/mac/Desktop/NewProject/.venv` (Python 3.9).

The working directory matters, because data paths in the scripts are relative:

- **headings, grammar, parsing**: run from inside `brain/ml`, e.g.
  `python3 grammar/data_prep/build_grammar_train_data.py`
- **ethics**: run from the repository root, e.g.
  `python brain/ml/ethics/train_ethics_v6.py`

Scripts that import a helper (`grammar_noise`, `ethics_split`, `train_headings`, `evaluate_headings`, …) find it because it is in the same folder.

## Pipeline order

- **Headings:** `parsing/parse_reports.py` → `headings/labeling/auto_label.py` → `headings/training/*` → `headings/evaluation/*`
- **Grammar:** `parsing/` → `headings/labeling/auto_label.py` (gives the Body text and splits) → `grammar/data_prep/extract_grammar_sentences.py` → `clean_grammar_sentences.py` → `build_grammar_eval_sets.py` → `build_grammar_train_data.py` → `grammar/training/train_t5_grammar.py` → `grammar/evaluation/*`
- **Ethics:** `ethics/embeddings/*` → `ethics/train_ethics_v5_clean.py` / `train_ethics_v6.py` → `ethics/evaluate_ethics.py`, `ethics/compare_ethics_versions.py`
