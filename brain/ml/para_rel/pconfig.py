"""Config for paragraph-relevance pipeline. Run all scripts from the PROJECT ROOT.
Override any path with env vars (PARAREL_*)."""
import os
from pathlib import Path

def _p(env, default): return Path(os.environ.get(env, default))

PARSED_DIR  = _p("PARAREL_PARSED_DIR", "brain/ml/data/parsed")
SPLITS_CSV  = _p("PARAREL_SPLITS_CSV", "brain/ml/data/labels/splits.csv")
WORK_DIR    = _p("PARAREL_WORK_DIR",   "brain/ml/data/para_rel")       # pairs + scores (gitignored)
RESULTS_DIR = _p("PARAREL_RESULTS_DIR", "results/para_rel")
MODEL_DIR   = _p("PARAREL_MODEL_DIR",  "brain/ml/models/para_rel_v1")  # fine-tuned cross-encoder folder

BASE_CE   = os.environ.get("PARAREL_BASE_CE", "cross-encoder/ms-marco-MiniLM-L-6-v2")
MINI_BI   = os.environ.get("PARAREL_MINI", "sentence-transformers/all-MiniLM-L6-v2")

SEED = 42
MIN_WORDS, MAX_WORDS_KEEP, STORE_WORDS = 25, 400, 200   # paragraph filter / stored length
MAX_PER_REPORT = 120        # cap so long reports don't dominate
N_HARD_NEG, N_EASY_NEG = 1, 1
RANK_SAMPLE = 400           # paragraphs per val/test split used for the "which section?" ranking test
CHAPTER_DROPOUT = 0.30      # training: hide the chapter name in 30% of rows
TARGET_LOCAL_ACC = 0.90     # accuracy wanted on paragraphs NOT sent to review
MAX_LEN = 256

for d in (WORK_DIR, RESULTS_DIR):
    d.mkdir(parents=True, exist_ok=True)
