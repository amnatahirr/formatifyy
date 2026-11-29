"""STAGE 3 (run on COLAB GPU or locally): fine-tune a cross-encoder on (section query, paragraph) pairs.
Upload pairs_train.jsonl + pairs_val.jsonl and this file + pconfig.py + textutil.py + pmetrics.py to Colab, then:
   !pip -q install transformers scikit-learn
   !python train_cross_encoder.py --train pairs_train.jsonl --val pairs_val.jsonl --out para_rel_v1 --epochs 3
Download the `para_rel_v1` folder to brain/ml/models/para_rel_v1/.
Chapter name is hidden in 30% of rows so the model still works when the app cannot supply it."""
import argparse, json, random, time
import numpy as np
import pconfig as C
from textutil import make_query


def read(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", default=str(C.WORK_DIR / "pairs_train.jsonl")); ap.add_argument("--val", default=str(C.WORK_DIR / "pairs_val.jsonl"))
    ap.add_argument("--base", default=C.BASE_CE); ap.add_argument("--out", default=str(C.MODEL_DIR))
    ap.add_argument("--epochs", type=int, default=3); ap.add_argument("--bs", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2e-5); ap.add_argument("--max-len", type=int, default=C.MAX_LEN)
    ap.add_argument("--max-train-rows", type=int, default=0); ap.add_argument("--max-val-rows", type=int, default=3000)
    a = ap.parse_args()
    import torch
    from torch.utils.data import DataLoader
    from transformers import AutoTokenizer, AutoModelForSequenceClassification, get_linear_schedule_with_warmup
    from sklearn.metrics import roc_auc_score
    random.seed(C.SEED); np.random.seed(C.SEED); torch.manual_seed(C.SEED)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    if dev == "cpu": print("[WARN] no GPU: training will be slow. On Colab: Runtime > Change runtime type > T4 GPU")
    tr, va = read(a.train), read(a.val)
    if a.max_train_rows: random.shuffle(tr); tr = tr[:a.max_train_rows]
    if a.max_val_rows and len(va) > a.max_val_rows: random.shuffle(va); va = va[:a.max_val_rows]
    tok = AutoTokenizer.from_pretrained(a.base)
    model = AutoModelForSequenceClassification.from_pretrained(a.base, num_labels=1, ignore_mismatched_sizes=True).to(dev)
    pos = sum(r["label"] for r in tr); neg = len(tr) - pos
    lossf = torch.nn.BCEWithLogitsLoss(pos_weight=torch.tensor(neg / max(1, pos), device=dev))

    def collate(rows):
        q = [make_query(r["heading"], "" if random.random() < C.CHAPTER_DROPOUT else r["chapter"]) for r in rows]
        enc = tok(q, [r["paragraph"] for r in rows], truncation="only_second", max_length=a.max_len, padding=True, return_tensors="pt")
        enc["labels"] = torch.tensor([float(r["label"]) for r in rows]); return enc

    dl = DataLoader(tr, batch_size=a.bs, shuffle=True, collate_fn=collate)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.01)
    steps = len(dl) * a.epochs
    sch = get_linear_schedule_with_warmup(opt, int(0.1 * steps), steps)
    scaler = torch.amp.GradScaler("cuda", enabled=(dev == "cuda"))

    def val_auc(use_chapter):
        model.eval(); sc = []
        with torch.no_grad():
            for i in range(0, len(va), 64):
                b = va[i:i + 64]
                enc = tok([make_query(r["heading"], r["chapter"] if use_chapter else "") for r in b], [r["paragraph"] for r in b],
                          truncation="only_second", max_length=a.max_len, padding=True, return_tensors="pt").to(dev)
                sc += torch.sigmoid(model(**enc).logits[:, 0].float()).cpu().tolist()
        model.train(); return roc_auc_score([r["label"] for r in va], sc)

    best, log, t0 = -1, [], time.time(); model.train()
    for ep in range(1, a.epochs + 1):
        tot = 0.0
        for i, batch in enumerate(dl, 1):
            labels = batch.pop("labels").to(dev); batch = {k: v.to(dev) for k, v in batch.items()}
            with torch.autocast(device_type="cuda", enabled=(dev == "cuda")):
                logits = model(**batch).logits[:, 0]
            loss = lossf(logits.float(), labels)
            opt.zero_grad(); scaler.scale(loss).backward(); scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); scaler.step(opt); scaler.update(); sch.step()
            tot += loss.item()
            if i % 100 == 0: print(f"epoch {ep} step {i}/{len(dl)} loss {tot/i:.4f}  ({time.time()-t0:.0f}s)", flush=True)
        ac, an = val_auc(True), val_auc(False); score = (ac + an) / 2
        print(f"== epoch {ep}: val AUC with chapter {ac:.4f}, without {an:.4f}", flush=True)
        log.append({"epoch": ep, "loss": tot / len(dl), "val_auc_chapter": ac, "val_auc_nochapter": an})
        if score > best:
            best = score; model.save_pretrained(a.out); tok.save_pretrained(a.out)
            print(f"   saved best -> {a.out}", flush=True)
    json.dump({"base": a.base, "args": vars(a), "log": log, "train_rows": len(tr)}, open(f"{a.out}/train_log.json", "w"), indent=2)
    print(f"[DONE] best mean val AUC {best:.4f}. Copy the folder `{a.out}` to brain/ml/models/para_rel_v1/")


if __name__ == "__main__":
    main()
