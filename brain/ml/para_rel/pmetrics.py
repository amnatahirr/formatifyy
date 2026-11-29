import numpy as np
from sklearn.metrics import roc_auc_score, f1_score, accuracy_score, precision_score, recall_score

def best_threshold(y, s):
    best, bt = -1, 0.5
    for t in np.unique(np.round(s, 3)):
        f = f1_score(y, s >= t, average="macro")
        if f > best: best, bt = f, float(t)
    return bt

def basic(y, s, t):
    """label 1 = paragraph belongs; flagged = score < t. prec/rec are for the IRRELEVANT (flagged) class."""
    p = (s >= t).astype(int); y = np.asarray(y)
    return {"auc": round(float(roc_auc_score(y, s)), 4) if len(set(y)) > 1 else None,
            "macro_f1": round(float(f1_score(y, p, average="macro")), 4),
            "acc": round(float(accuracy_score(y, p)), 4),
            "flag_precision": round(float(precision_score(1 - y, 1 - p, zero_division=0)), 4),
            "flag_recall": round(float(recall_score(1 - y, 1 - p, zero_division=0)), 4)}

def band_table(y, s, t, widths=np.arange(0.0, 0.46, 0.02)):
    y = np.asarray(y); rows = []
    for w in widths:
        out = (s < t - w) | (s > t + w); n = int(out.sum())
        acc = float(((s[out] >= t).astype(int) == y[out]).mean()) if n else float("nan")
        rows.append({"half_width": round(float(w), 2), "pct_to_review": round(100 * (1 - n / len(s)), 1), "local_acc": round(acc, 4)})
    return rows

def pick_band(rows, target):
    valid = [r for r in rows if r["local_acc"] == r["local_acc"]]
    ok = [r for r in valid if r["local_acc"] >= target]
    if ok: return ok[0], True
    return max(valid, key=lambda r: (r["local_acc"], -r["pct_to_review"])), False

def rank_metrics(ids, labels, scores):
    """ids = paragraph id per row; does the TRUE section get the top score among that paragraph's sections?"""
    import pandas as pd
    d = pd.DataFrame({"i": ids, "l": labels, "s": scores}); r1 = mrr = n = 0
    for _, g in d.groupby("i"):
        if g.l.sum() != 1 or len(g) < 2: continue
        s = g.s.values; pos = s[g.l.values == 1][0]
        rank = 1 + int((s > pos).sum()) + 0.5 * int(((s == pos).sum() - 1))
        r1 += rank <= 1.5; mrr += 1.0 / rank; n += 1
    return {"recall_at_1": round(r1 / n, 4) if n else None, "mrr": round(mrr / n, 4) if n else None, "n_paras": n}

def detect_at_fpr(y, s, neg_type, fpr=0.05):
    """Flag threshold chosen so only `fpr` of GOOD paragraphs are flagged; then % of misplaced ones caught."""
    y = np.asarray(y); neg_type = np.asarray(neg_type)
    t = float(np.quantile(s[y == 1], fpr))
    out = {"threshold_at_5pct_false_flags": round(t, 3)}
    for nt in ("hard", "easy"):
        m = neg_type == nt
        out[f"caught_{nt}"] = round(float((s[m] < t).mean()), 4) if m.any() else None
    return out
