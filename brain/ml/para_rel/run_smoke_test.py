"""End-to-end SMOKE TEST on synthetic reports with the FAKE scorer (no downloads, ~20 s).
Proves parsing, filters, split/leakage checks, pairs, scoring cache, thresholds, evaluation and the inference API work.
The numbers mean NOTHING about real model quality.  Run:  python run_smoke_test.py"""
import json, os, random, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOPICS = {"Login Module": "login password authentication credential session token user account verify",
          "Database Design": "database schema table query index record primary foreign storage relational",
          "Payment Gateway": "payment checkout transaction invoice refund card gateway billing merchant order",
          "User Interface": "interface screen button layout navigation widget menu colour display responsive",
          "Network Architecture": "network server router bandwidth latency protocol packet cluster firewall deployment",
          "Report Generation": "report export summary chart pdf statistics filter monthly dashboard print",
          "Notification Service": "notification alert email message reminder push subscribe delivery queue template",
          "Inventory Control": "inventory stock warehouse supplier item quantity shipment barcode reorder catalog",
          "Test Cases": "testing unit case bug defect regression coverage scenario automated assertion",
          "Security Policy": "security encryption permission role access audit breach policy vulnerability protect"}
FILL = "the system will be used by staff and managers to complete their daily work in an easy and reliable way for all users".split()


def para(rng, vocab):
    w = [rng.choice(vocab.split()) for _ in range(20)] + [rng.choice(FILL) for _ in range(18)]
    rng.shuffle(w); s = " ".join(w); return s[0].upper() + s[1:] + "."


def make(root):
    (root / "parsed").mkdir(parents=True); rng = random.Random(3); names = []
    boiler = "This report has been written by the project team under the supervision of the department and every claim in it is supported by the references listed at the end of the document."
    for r in range(30):
        name = f"CS{r:02d}_Synthetic Project {r}"; names.append(name); blocks = []
        def add(text, fs=11, bold=False):
            blocks.append({"report": name, "idx": len(blocks), "page": len(blocks) // 8 + 1, "text": text, "font_size": fs, "bold": bold,
                           "font": "TNR", "x0": 72, "y0": 40 + 14 * (len(blocks) % 8), "style": "Normal", "source": "pdf"})
        add("Declaration", 16, True); add("This is to certify that, I am a student and this work is my own " + " ".join(FILL))
        add("Chapter 1: Introduction", 18, True); add("1.1 Background", 14, True)
        for _ in range(3): add(para(rng, rng.choice(list(TOPICS.values()))))          # overview paragraphs: must NOT be used
        add(boiler)
        topics = rng.sample(list(TOPICS), 9); k = 0
        for ch, n in (("Chapter 3: System Design", 4), ("Chapter 4: Implementation", 3), ("Chapter 5: Testing", 2)):
            add(ch, 18, True)
            for _ in range(n):
                tname = topics[k]; k += 1; add(f"{ch.split(':')[0][8:]}.{k} {tname} Design", 14, True)
                for _ in range(4): add(para(rng, TOPICS[tname] + ' ' + tname.lower()))
                if k == 1: add(boiler)       # same sentence in EVERY report: duplicates must not leak across splits
                add("• this is a bullet item about the " + tname.lower() + " " + " ".join(FILL) + " " + " ".join(FILL[:6])); add("P a g e | 8"); add("task and it is ranked first in the list of the " + " ".join(FILL))
                add(f"{tname} Our software will handle every request for the {tname.lower()} " + " ".join(rng.sample(FILL, 12)) + " and so on.")  # glued heading
        with open(root / "parsed" / f"{name}.jsonl", "w") as f:
            for b in blocks: f.write(json.dumps(b) + "\n")
    with open(root / "splits.csv", "w") as f:
        f.write("report,group,split\n")
        for i, n in enumerate(names): f.write(f"{n},g{i},{'train' if i < 20 else 'val' if i < 25 else 'test'}\n")


def run(script, env, *args):
    r = subprocess.run([sys.executable, str(HERE / script), *args], env=env, capture_output=True, text=True, cwd=env["ROOT"])
    if r.returncode != 0: print(r.stdout[-1500:], r.stderr[-2500:]); raise SystemExit(f"FAILED: {script}")
    return r.stdout


def main():
    root = Path(tempfile.mkdtemp(prefix="pararel_smoke_")); make(root)
    env = {**os.environ, "ROOT": str(root), "PARAREL_PARSED_DIR": str(root / "parsed"), "PARAREL_SPLITS_CSV": str(root / "splits.csv"),
           "PARAREL_WORK_DIR": str(root / "work"), "PARAREL_RESULTS_DIR": str(root / "results"), "PARAREL_MODEL_DIR": str(root / "model")}
    print("S1 build pairs ...", end=" "); out = run("s1_build_pairs.py", env); assert "must be 0)" in out
    sm = json.load(open(root / "results" / "build_summary.json")); c = sm["counts"]; print("ok"); print("   ", c)
    for k in ("drop_bullet_or_numbered", "drop_lowercase_start", "drop_glued_heading", "drop_overview_or_front_matter", "drop_dup_other_split"):
        assert c.get(k, 0) > 0, f"expected filter did not fire: {k}"
    assert all(sm["per_split"][s]["pos"] > 0 for s in ("train", "val", "test"))
    ps = sm["per_split"]; assert ps["train"]["neg"] >= ps["train"]["pos"], "negatives missing"
    tr = [json.loads(l) for l in open(root / "work" / "pairs_train.jsonl")]
    assert not any("written by the project team" in r["paragraph"] for r in tr), "boilerplate leaked into train"
    assert not any(r["paragraph"].startswith("task and it") or r["paragraph"].startswith("•") for r in tr)
    ov = {r["heading"].lower() for r in tr}; assert "background" not in ov and "introduction" not in ov and "declaration" not in ov
    print("S2 score (fake) ...", end=" "); out = run("s2_score_and_threshold.py", env, "--model", "fake"); print("ok"); print("   ", out.strip().splitlines()[-1])
    print("S4 gold sheet ...", end=" "); run("s4_gold_sheet.py", env, "--n", "60")
    import pandas as pd
    g = pd.read_csv(root / "work" / "gold_sheet.csv"); g["your_label"] = 1; g.to_csv(root / "work" / "gold_sheet.csv", index=False); print("ok")
    print("S5 evaluate ...", end=" "); out = run("s5_evaluate.py", env); print("ok"); print(out)
    res = pd.read_csv(root / "results" / "test_results.csv"); a = res[res["chapter given"] == "yes"].auc.iloc[0]
    assert a > 0.85, f"fake scorer AUC too low: {a}"; assert res.recall_at_1.notna().all()
    os.environ.update({k: v for k, v in env.items() if k.startswith("PARAREL")}); sys.path.insert(0, str(HERE))
    from para_relevance_local import LocalParaRelevance; from scorers import FakeScorer
    r = LocalParaRelevance(scorer=FakeScorer())
    ptxt = para(random.Random(1), TOPICS["Login Module"])
    good = r.score(ptxt, "3.1 Login Module Design", "System Design"); bad = r.score(ptxt, "4.2 Network Architecture Design", "Implementation")
    skip1 = r.score(ptxt, "1.1 Background", "Introduction"); skip2 = r.score("• short bullet", "3.1 Login Module Design")
    print("inference:", {k: round(good[k], 3) for k in ("score",)}, round(bad["score"], 3), skip1, skip2)
    assert good["score"] > bad["score"] and skip1["skipped"] and skip2["skipped"]
    print(f"\nSMOKE TEST PASSED  (work dir: {root})")


if __name__ == "__main__":
    main()
