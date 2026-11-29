"""Inference API for the app (no internet, no API key).
    from para_relevance_local import LocalParaRelevance
    r = LocalParaRelevance()                 # loads brain/ml/models/para_rel_v1 once
    r.score(paragraph, heading, chapter="")  ->
      {"skipped": False, "score": .., "relevant": bool, "needs_review": bool, "confidence": ..}
Paragraphs that are too short / lists / captions, and Introduction/Conclusion-type sections, are skipped (never flagged)."""
import json
from pathlib import Path
import pconfig as C
from textutil import make_query, paragraph_ok, is_overview
from scorers import CrossEncoderScorer


class LocalParaRelevance:
    def __init__(self, model_dir=None, scorer=None):
        d = model_dir or C.MODEL_DIR
        self.sc = scorer or CrossEncoderScorer(d, "ce_finetuned")
        self.dec = json.loads((Path(d) / "decision.json").read_text()) if scorer is None else {"t_dec": 0.5, "band_half_width": 0.1}

    def score_many(self, items):
        """items: list of dicts(paragraph, heading, chapter?)"""
        res, todo = [None] * len(items), []
        for i, it in enumerate(items):
            ok, why = paragraph_ok(it["paragraph"])
            if not ok or is_overview(it["heading"]):
                res[i] = {"skipped": True, "reason": why or "overview_section", "needs_review": False, "relevant": True}
            else: todo.append(i)
        if todo:
            sc = self.sc.score([make_query(items[i]["heading"], items[i].get("chapter", "")) for i in todo], [items[i]["paragraph"] for i in todo])
            t, w = self.dec["t_dec"], self.dec["band_half_width"]
            for i, s in zip(todo, sc):
                res[i] = {"skipped": False, "score": float(s), "relevant": bool(s >= t), "needs_review": bool(t - w <= s <= t + w),
                          "confidence": float(max(s, 1 - s))}
        return res

    def score(self, paragraph, heading, chapter=""):
        return self.score_many([{"paragraph": paragraph, "heading": heading, "chapter": chapter}])[0]
