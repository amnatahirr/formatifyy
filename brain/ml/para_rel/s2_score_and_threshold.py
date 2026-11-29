"""STAGE 2/4: score val + test + ranking sets with one scorer, cache scores, pick threshold and review band on VAL only.
  python brain/ml/para_rel/s2_score_and_threshold.py --model bi_minilm      # baseline 1 (zero-shot MiniLM cosine)
  python brain/ml/para_rel/s2_score_and_threshold.py --model ce_pretrained  # baseline 2 (zero-shot cross-encoder)
  python brain/ml/para_rel/s2_score_and_threshold.py --model ce_finetuned   # YOUR model (after training)
  (--model fake is for the smoke test only)"""
import argparse, json
import numpy as np, pandas as pd
import pconfig as C
from textutil import make_query
from scorers import get_scorer
from pmetrics import *


def score_df(sc, df, use_chapter):
    q = [make_query(h, c if use_chapter else "") for h, c in zip(df.heading, df.chapter)]
    return sc.score(q, df.paragraph.tolist())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--model", required=True); a = ap.parse_args()
    sc = get_scorer(a.model)
    files = {"pv": "pairs_val", "pt": "pairs_test", "rt": "rank_test"}
    rows = []
    for kind, stem in files.items():
        p = C.WORK_DIR / f"{stem}.jsonl"
        if not p.exists(): continue
        df = pd.read_json(p, lines=True, dtype={"paragraph": str, "heading": str, "chapter": str})
        for mode in ("chap", "nochap"):
            s = score_df(sc, df, mode == "chap")
            rows.append(pd.DataFrame({"kind": kind, "mode": mode, "pair_id": df.pair_id, "score": s}))
            print(f"[scored] {stem} ({mode}): {len(df)} rows")
    out = pd.concat(rows); (C.WORK_DIR / "scores").mkdir(exist_ok=True)
    out.to_csv(C.WORK_DIR / "scores" / f"{a.model}.csv", index=False)
    pv = pd.read_json(C.WORK_DIR / "pairs_val.jsonl", lines=True)
    yv = []; sv = []
    for mode in ("chap", "nochap"):                       # one threshold that works with or without chapter
        m = out[(out.kind == "pv") & (out["mode"] == mode)].set_index("pair_id").score
        yv += pv.label.tolist(); sv += m.loc[pv.pair_id].tolist()
    yv, sv = np.array(yv), np.array(sv)
    t = best_threshold(yv, sv); table = band_table(yv, sv, t); chosen, reached = pick_band(table, C.TARGET_LOCAL_ACC)
    dec = {"model": a.model, "t_dec": t, "band_half_width": chosen["half_width"], "band_reached_target": reached,
           "pct_to_review_val": chosen["pct_to_review"], "local_acc_val": chosen["local_acc"], "val_metrics": basic(yv, sv, t)}
    pd.DataFrame(table).to_csv(C.RESULTS_DIR / f"threshold_table_val_{a.model}.csv", index=False)
    (C.RESULTS_DIR / f"decision_{a.model}.json").write_text(json.dumps(dec, indent=2))
    if a.model == "ce_finetuned":
        C.MODEL_DIR.mkdir(parents=True, exist_ok=True); (C.MODEL_DIR / "decision.json").write_text(json.dumps(dec, indent=2))
    print(f"[OK] {a.model}: t_dec={t:.3f} (val only)  band ±{chosen['half_width']}: {chosen['pct_to_review']}% to review, "
          f"local acc {chosen['local_acc']} ({'target met' if reached else 'TARGET NOT MET'})  val={dec['val_metrics']}")


if __name__ == "__main__":
    main()
