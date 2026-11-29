# para_rel: paragraph relevance (local model, no API). Backend first, app later.

Copy this folder to `brain/ml/para_rel/`. Run every command from the PROJECT ROOT (D:\Documents\formatifyy).
Defaults already point to your folders (brain/ml/data/parsed, brain/ml/data/labels/splits.csv). Override with PARAREL_* env vars (see pconfig.py).
Needs: pip install numpy pandas scikit-learn sentence-transformers transformers torch

## Gate 0: plumbing test (no downloads). Must end with SMOKE TEST PASSED
    python brain/ml/para_rel/run_smoke_test.py

## Gate 1: build pairs from YOUR 265 reports. Needs "(must be 0)" leakage check = 0
    python brain/ml/para_rel/s1_build_pairs.py
Read results/para_rel/build_summary.json: paragraphs per split, pos/neg, and what each filter dropped
(bullets, glued headings, lowercase continuation lines, front matter, overview sections, duplicates).
Sanity check: open data/para_rel/pairs_train.jsonl, read 20 random rows: do they look like real paragraphs under the right section?

## Gate 2: baselines (no training). This is the "before" of your table
    python brain/ml/para_rel/s2_score_and_threshold.py --model bi_minilm
    python brain/ml/para_rel/s2_score_and_threshold.py --model ce_pretrained
    python brain/ml/para_rel/s5_evaluate.py
(ce_pretrained uses cross-encoder/ms-marco-MiniLM-L-6-v2: check the name exists on Hugging Face, else set PARAREL_BASE_CE.)

## Gate 3: train. First a 2-minute dry run to make sure the loop works on your machine:
    python brain/ml/para_rel/train_cross_encoder.py --max-train-rows 200 --max-val-rows 100 --epochs 1 --bs 8 --out brain/ml/models/_dryrun
Then the real run on Colab (T4 GPU): upload pairs_train.jsonl, pairs_val.jsonl, train_cross_encoder.py, pconfig.py, textutil.py
    !pip -q install transformers scikit-learn
    !python train_cross_encoder.py --train pairs_train.jsonl --val pairs_val.jsonl --out para_rel_v1 --epochs 3
Download folder para_rel_v1 -> brain/ml/models/para_rel_v1/ . Val AUC must beat the pretrained baseline clearly.
If it does not, the problem is the data (Gate 1), not the model.

## Gate 4: threshold + review band for YOUR model (val only; writes decision.json into the model folder)
    python brain/ml/para_rel/s2_score_and_threshold.py --model ce_finetuned

## Gate 5: hand-label the gold set (test reports only), then evaluate
    python brain/ml/para_rel/s4_gold_sheet.py --n 300
    # read data/para_rel/gold_sheet.html, fill your_label (1/0/?) in gold_sheet.csv. Do NOT look at model scores.
    python brain/ml/para_rel/s5_evaluate.py          # -> results/para_rel/comparison.md

## Gate 6: inference API check (what the app will call)
    python -c "import sys; sys.path.insert(0,'brain/ml/para_rel'); from para_relevance_local import LocalParaRelevance as L; m=L(); print(m.score('PARAGRAPH TEXT (25+ words)...','3.2 Database Design','System Design'))"

Only after all gates pass do we wire it into para_relevance.py / dispatcher.py (ENGINE=local, old Claude code untouched).
