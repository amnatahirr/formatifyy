"""STAGE 6: final tables on the TEST split (+ gold set if labelled). Thresholds come from VAL only.
Run after s2_score_and_threshold.py for each model:  python brain/ml/para_rel/s5_evaluate.py"""
import json
import numpy as np, pandas as pd
import pconfig as C
from pmetrics import *

NAMES = {"bi_minilm": "MiniLM cosine (zero-shot)", "ce_pretrained": "Cross-encoder pretrained (zero-shot)",
         "ce_finetuned": "Cross-encoder FINE-TUNED (ours)", "fake": "fake (smoke test)"}


def md(df):
    df = df.copy(); df.columns = [str(c) for c in df.columns]
    o = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    for _, r in df.iterrows(): o.append("| " + " | ".join("" if (isinstance(v, float) and v != v) or v is None else str(v) for v in r) + " |")
    return "\n".join(o)


def main():
    pt = pd.read_json(C.WORK_DIR / "pairs_test.jsonl", lines=True, dtype={"paragraph": str})
    rp = C.WORK_DIR / "rank_test.jsonl"; rt = pd.read_json(rp, lines=True) if rp.exists() else None
    gp = C.WORK_DIR / "gold_sheet.csv"; gold = None
    if gp.exists():
        g = pd.read_csv(gp); g = g[g.your_label.astype(str).isin(["0", "1", "0.0", "1.0"])]
        if len(g) >= 20: gold = g.assign(gold=g.your_label.astype(float).astype(int))[["pair_id", "gold"]]
    rows, grows = [], []
    for key in ["bi_minilm", "ce_pretrained", "ce_finetuned", "fake"]:
        sp = C.WORK_DIR / "scores" / f"{key}.csv"; dp = C.RESULTS_DIR / f"decision_{key}.json"
        if not (sp.exists() and dp.exists()): continue
        S = pd.read_csv(sp); dec = json.loads(dp.read_text()); t, w = dec["t_dec"], dec["band_half_width"]
        for mode in ("chap", "nochap"):
            s_t = S[(S.kind == "pt") & (S["mode"] == mode)].set_index("pair_id").score.loc[pt.pair_id].values; y = pt.label.values
            r = {"method": NAMES[key], "chapter given": "yes" if mode == "chap" else "no", **basic(y, s_t, t)}
            if rt is not None:
                s_r = S[(S.kind == "rt") & (S["mode"] == mode)].set_index("pair_id").score.loc[rt.pair_id].values
                r.update(rank_metrics(rt.para_id.values, rt.label.values, s_r))
            r.update(detect_at_fpr(y, s_t, pt.neg_type.values))
            out = (s_t < t - w) | (s_t > t + w)
            r["pct_review"] = round(100 * (1 - out.mean()), 1); r["local_acc"] = round(float(((s_t[out] >= t).astype(int) == y[out]).mean()), 4) if out.any() else None
            rows.append(r)
            if gold is not None:
                m = gold.merge(pd.DataFrame({"pair_id": pt.pair_id, "s": s_t, "auto": y}), on="pair_id")
                grows.append({"method": NAMES[key], "chapter given": r["chapter given"], "n": len(m), **basic(m.gold.values, m.s.values, t),
                              "auto_vs_hand_agreement": round(float((m.gold.values == m.auto.values).mean()), 4)})
    if not rows: raise SystemExit("no scores found: run s2_score_and_threshold.py first")
    res = pd.DataFrame(rows); res.to_csv(C.RESULTS_DIR / "test_results.csv", index=False)
    text = ["# Paragraph relevance results (TEST split, unseen reports)\n",
            "flag_precision / flag_recall = about paragraphs flagged as NOT belonging. caught_hard/easy = % of misplaced paragraphs caught "
            "when only 5% of good paragraphs may be wrongly flagged (synthetic misplacement test). Threshold and review band chosen on val only.\n", md(res)]
    print(md(res))
    if grows:
        gr = pd.DataFrame(grows); gr.to_csv(C.RESULTS_DIR / "gold_results.csv", index=False)
        text += ["\n\n## Hand-labelled gold set\n", md(gr)]; print("\nGOLD\n" + md(gr))
    else: print("\n[INFO] no labelled gold set yet (s4_gold_sheet.py, then fill your_label)")
    text.append("\n\nNo API (Claude) baseline was measured: baselines are zero-shot local models.")
    (C.RESULTS_DIR / "comparison.md").write_text("\n".join(text), encoding="utf-8"); print(f"\n[OK] {C.RESULTS_DIR/'comparison.md'}")


if __name__ == "__main__":
    main()
