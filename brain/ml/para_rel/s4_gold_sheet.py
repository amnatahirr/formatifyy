"""STAGE 5: hand-label sheet from TEST reports. Scores/auto-labels are NOT shown. Fill `your_label`:
 1 = this paragraph belongs in this section, 0 = it does not, ? = cannot tell.
Run: python brain/ml/para_rel/s4_gold_sheet.py [--n 300]   -> gold_sheet.csv + gold_sheet.html in the work dir"""
import argparse, html
import pandas as pd
import pconfig as C

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=300); a = ap.parse_args()
df = pd.read_json(C.WORK_DIR / "pairs_test.jsonl", lines=True, dtype={"paragraph": str})
want = {"pos": int(a.n * .5), "hard": int(a.n * .33), "easy": a.n - int(a.n * .5) - int(a.n * .33)}
g = pd.concat([df[df.neg_type == k].sample(min(n, (df.neg_type == k).sum()), random_state=C.SEED) for k, n in want.items()])
g = g.sample(frac=1, random_state=C.SEED).reset_index(drop=True); g["row"] = g.index + 1; g["your_label"] = ""
g["paragraph_short"] = g.paragraph.str.split().str[:90].str.join(" ")
g[["row", "pair_id", "report", "chapter", "heading", "paragraph_short", "your_label"]].to_csv(C.WORK_DIR / "gold_sheet.csv", index=False)
cards = "".join(f"<div style='border:1px solid #ccc;margin:8px;padding:10px;max-width:900px'><b>#{r.row}</b> <small>{html.escape(r.report)}</small><br>"
                f"<b>Section:</b> {html.escape(str(r.chapter))} | {html.escape(str(r.heading))}<br><b>Paragraph:</b> {html.escape(r.paragraph_short)} ...<br>"
                f"<i>Does this paragraph belong in this section? 1 / 0 / ?</i></div>" for r in g.itertuples())
(C.WORK_DIR / "gold_sheet.html").write_text("<html><body style='font-family:sans-serif'>" + cards + "</body></html>", encoding="utf-8")
print(f"[OK] {len(g)} rows -> {C.WORK_DIR/'gold_sheet.csv'} ; read them in gold_sheet.html, fill `your_label` in the CSV. Do NOT look at model scores.")
