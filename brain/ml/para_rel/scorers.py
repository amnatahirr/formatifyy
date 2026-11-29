"""Scorers: score(queries, paragraphs) -> np.array in [0,1] (higher = paragraph belongs to the section).
fake = smoke-test only | bi_minilm = zero-shot MiniLM cosine | ce_pretrained = zero-shot cross-encoder
ce_finetuned = YOUR fine-tuned cross-encoder (folder made by train_cross_encoder.py)"""
import hashlib, re
import numpy as np
import pconfig as C


class FakeScorer:
    name = "fake"; dim = 4096
    def _v(self, s):
        v = np.zeros(self.dim, np.float32)
        for w in re.findall(r"[a-z0-9]+", s.lower()):
            v[int(hashlib.md5(w.encode()).hexdigest()[:6], 16) % self.dim] += 1
        n = np.linalg.norm(v); return v / n if n else v
    def score(self, queries, paras, bs=0):
        return np.array([max(0.0, float(self._v(q) @ self._v(p))) * 4 for q, p in zip(queries, paras)]).clip(0, 1)


class BiEncoderScorer:
    name = "bi_minilm"
    def __init__(self, model=None):
        from sentence_transformers import SentenceTransformer
        self.m = SentenceTransformer(model or C.MINI_BI)
    def score(self, queries, paras, bs=64):
        q = self.m.encode(list(queries), batch_size=bs, normalize_embeddings=True, show_progress_bar=False)
        p = self.m.encode(list(paras), batch_size=bs, normalize_embeddings=True, show_progress_bar=False)
        return (np.einsum("ij,ij->i", q, p) + 1) / 2


class CrossEncoderScorer:
    def __init__(self, path_or_name, name="ce", device=None):
        import torch
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        self.torch, self.name = torch, name
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.tok = AutoTokenizer.from_pretrained(str(path_or_name))
        self.m = AutoModelForSequenceClassification.from_pretrained(str(path_or_name)).to(self.device).eval()
    def score(self, queries, paras, bs=64):
        torch = self.torch; q, p = list(queries), list(paras)
        order = np.argsort([len(x) for x in p]); out = np.zeros(len(p), np.float32)   # length-sorted = faster on CPU
        with torch.no_grad():
            for i in range(0, len(p), bs):
                idx = order[i:i + bs]
                enc = self.tok([q[j] for j in idx], [p[j] for j in idx], truncation="only_second", max_length=C.MAX_LEN,
                               padding=True, return_tensors="pt").to(self.device)
                lg = self.m(**enc).logits
                lg = lg[:, 0] if lg.shape[-1] == 1 or lg.dim() == 1 else lg[:, -1]
                out[idx] = torch.sigmoid(lg.float()).cpu().numpy()
        return out


def get_scorer(kind):
    if kind == "fake": return FakeScorer()
    if kind == "bi_minilm": return BiEncoderScorer()
    if kind == "ce_pretrained": return CrossEncoderScorer(C.BASE_CE, "ce_pretrained")
    if kind == "ce_finetuned": return CrossEncoderScorer(C.MODEL_DIR, "ce_finetuned")
    raise ValueError(kind)
