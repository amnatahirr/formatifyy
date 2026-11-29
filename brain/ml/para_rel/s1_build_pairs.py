"""STAGE 1: build (paragraph, section) pairs from the parsed reports.
  positive (1)      paragraph + the section it really sits under
  hard negative (0) same paragraph + a section of ANOTHER chapter of the same report
  easy negative (0) same paragraph + a section of another report (same split)
Filters: bullets, footers, lowercase continuation lines, dot leaders, glued headings, front/back matter,
Introduction/Conclusion-type sections (they mention everything). Project-level split from splits.csv.
Run:  python brain/ml/para_rel/s1_build_pairs.py"""
import json, random, hashlib, collections
import numpy as np, pandas as pd
import pconfig as C
from textutil import *

PRIO = {"test": 0, "val": 1, "train": 2}


def main():
    rng = random.Random(C.SEED)
    sp = pd.read_csv(C.SPLITS_CSV); split_of = dict(zip(sp["report"], sp["split"]))
    S = collections.Counter(); reports, items = {}, []
    for f in sorted(C.PARSED_DIR.glob("*.jsonl")):
        blocks = read_jsonl(f)
        if not blocks: continue
        rep = blocks[0].get("report", f.stem); split = split_of.get(rep) or split_of.get(f.stem)
        if split is None: S["reports_not_in_splits"] += 1; continue
        secs, paras, drops = parse_report(blocks)
        S.update({f"drop_{k}": v for k, v in drops.items()}); S["reports_used"] += 1; S["paragraphs_kept_raw"] += len(paras)
        reports[rep] = {"split": split, "secs": [s for s in secs if s["ok"]], "all": {s["sec_id"]: s for s in secs}}
        for p in paras: items.append({"report": rep, "split": split, **p})
    # exact-duplicate removal (boilerplate text): strictest split wins, one copy per split
    best = {}
    for it in items:
        it["h"] = hashlib.md5(norm(it["text"]).encode()).hexdigest(); best[it["h"]] = min(best.get(it["h"], 9), PRIO[it["split"]])
    seen, final = set(), []
    for it in items:
        if PRIO[it["split"]] != best[it["h"]]: S["drop_dup_other_split"] += 1
        elif (it["h"], it["split"], it["report"]) in seen: S["drop_dup_same_report"] += 1
        else: seen.add((it["h"], it["split"], it["report"])); final.append(it)
    byrep = collections.defaultdict(list)
    for it in final: byrep[it["report"]].append(it)
    final = []
    for rep, lst in byrep.items():                     # cap per report
        if len(lst) > C.MAX_PER_REPORT: S["drop_cap_per_report"] += len(lst) - C.MAX_PER_REPORT; lst = rng.sample(lst, C.MAX_PER_REPORT)
        final += lst
    pool = {s: [(r, t) for r, v in reports.items() if v["split"] == s for t in v["secs"]] for s in PRIO}
    pairs = {s: [] for s in PRIO}; paras_by_split = {s: [] for s in PRIO}
    for n, it in enumerate(final):
        rep, split = it["report"], it["split"]; R = reports[rep]; true = R["all"][it["sec_id"]]
        pid = f"{split}-p{n:06d}"; txt = " ".join(it["text"].split()[:C.STORE_WORDS])
        def row(sec, label, nt):
            return {"pair_id": "", "para_id": pid, "split": split, "report": rep, "paragraph": txt, "heading": clean_heading(sec["heading"]),
                    "chapter": clean_heading(sec["chapter"]), "sec_id": sec["sec_id"], "label": label, "neg_type": nt}
        pairs[split].append(row(true, 1, "pos")); paras_by_split[split].append((it, true, pid, txt))
        cand = [t for t in R["secs"] if t["sec_id"] != true["sec_id"] and norm(clean_heading(t["heading"])) != norm(clean_heading(true["heading"]))
                and jaccard(t["heading"], true["heading"]) < 0.5]
        strict = [t for t in cand if true["chapter"] and t["chapter"] and norm(t["chapter"]) != norm(true["chapter"])]
        far = [t for t in cand if abs(t["sec_id"] - true["sec_id"]) >= 3]
        use = strict or far
        if not use: S["no_hard_negative_available"] += 1
        for t in rng.sample(use, min(C.N_HARD_NEG, len(use))): pairs[split].append(row(t, 0, "hard"))
        others = [t for r, t in pool[split] if r != rep and jaccard(t["heading"], true["heading"]) < 0.5]
        for t in rng.sample(others, min(C.N_EASY_NEG, len(others))): pairs[split].append(row(t, 0, "easy"))
    out = C.WORK_DIR; summary = {"counts": dict(S), "final_paragraphs": len(final), "per_split": {}}
    for s, rows in pairs.items():
        for i, r in enumerate(rows): r["pair_id"] = f"{s}-{i:06d}"
        with open(out / f"pairs_{s}.jsonl", "w", encoding="utf-8") as f:
            for r in rows: f.write(json.dumps(r) + "\n")
        pos = sum(r["label"] for r in rows)
        summary["per_split"][s] = {"paragraphs": pos, "pairs": len(rows), "pos": pos, "neg": len(rows) - pos, "reports": len({r["report"] for r in rows})}
    for s in ("val", "test"):                           # ranking set: all eligible sections of the report, sampled paragraphs
        L = paras_by_split[s]; L = rng.sample(L, min(C.RANK_SAMPLE, len(L))); rows = []
        for it, true, pid, txt in L:
            for t in reports[it["report"]]["secs"]:
                if t["sec_id"] != true["sec_id"] and norm(clean_heading(t["heading"])) == norm(clean_heading(true["heading"])): continue
                rows.append({"pair_id": f"rank-{s}-{len(rows):06d}", "para_id": pid, "split": s, "report": it["report"], "paragraph": txt,
                             "heading": clean_heading(t["heading"]), "chapter": clean_heading(t["chapter"]), "sec_id": t["sec_id"],
                             "label": int(t["sec_id"] == true["sec_id"]), "neg_type": "rank"})
        with open(out / f"rank_{s}.jsonl", "w", encoding="utf-8") as f:
            for r in rows: f.write(json.dumps(r) + "\n")
    (C.RESULTS_DIR / "build_summary.json").write_text(json.dumps(summary, indent=2))
    hs = {s: {json.loads(l)["para_id"] for l in open(out / f"pairs_{s}.jsonl")} for s in PRIO}
    txt = {s: {hashlib.md5(norm(json.loads(l)["paragraph"]).encode()).hexdigest() for l in open(out / f"pairs_{s}.jsonl")} for s in PRIO}
    leak = len(txt["train"] & txt["test"]) + len(txt["train"] & txt["val"]) + len(txt["val"] & txt["test"])
    print(json.dumps(summary, indent=2)); print(f"\n[CHECK] identical paragraphs shared across splits: {leak} (must be 0)")
    if leak: raise SystemExit("LEAKAGE FOUND")


if __name__ == "__main__":
    main()
