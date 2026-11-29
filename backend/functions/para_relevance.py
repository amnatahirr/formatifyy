"""
functions/para_relevance.py — Paragraph relevance checker.


Checks whether each paragraph belongs under its current heading context.

Two engines, chosen by PARA_REL_ENGINE (see engine.py):
  claude (default)  asks Claude; also returns the heading it should be under.
  local             our cross-encoder (brain/ml/para_rel); soft suggestion only,
                    no target heading. Falls back to Claude if it cannot run.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import threading
from pathlib import Path
from typing import Any, Dict, List

import anthropic

from models import Batch

# Import centralized model config — never hardcode the model string
from config import ANALYSIS_MODEL
from engine import PARA_REL_ENGINE

_REPO_ROOT = Path(__file__).resolve().parents[2]
_PACKAGE_DIR = _REPO_ROOT / "brain" / "ml" / "para_rel"
_DEFAULT_MODEL_DIR = _REPO_ROOT / "brain" / "ml" / "models" / "para_rel_v1"
_CHAPTER_RE = re.compile(r"^\s*chapter\s+(\d+|[ivx]+)\b", re.I)

_local_model: Any = None
_local_load_failed = False
_load_lock = threading.Lock()
# One inference at a time: the HF fast tokenizer is not safe to share between threads.
_infer_lock = threading.Lock()
_counts = {"skipped": 0, "needs_review": 0, "relevant": 0, "flagged": 0}


async def check_para_relevance(
    client: anthropic.AsyncAnthropic,
    batch: Batch,
) -> List[Dict[str, Any]]:
    """Run the configured engine; any local failure falls back to Claude."""
    if PARA_REL_ENGINE == "local":
        try:
            model = await asyncio.to_thread(_get_local_model)
            if model is not None:
                return await asyncio.to_thread(_check_local, model, batch)
        except Exception as exc:
            print(f"[para_relevance] WARNING: local inference failed, using Claude: {exc!r}")
    return await _check_with_claude(client, batch)


def _get_local_model() -> Any:
    """Load LocalParaRelevance once. Returns None (and warns once) if it cannot load."""
    global _local_model, _local_load_failed
    with _load_lock:
        if _local_model is not None or _local_load_failed:
            return _local_model
        try:
            model_dir = Path(os.getenv("PARAREL_MODEL_DIR") or _DEFAULT_MODEL_DIR)
            if not model_dir.is_absolute():
                model_dir = _REPO_ROOT / model_dir
            # Checked here so a missing folder is never treated as a Hugging Face model name.
            if not (model_dir / "decision.json").is_file():
                raise FileNotFoundError(f"no decision.json in {model_dir}")
            # pconfig creates these folders on import, relative to the CWD (backend/) by default.
            os.environ.setdefault("PARAREL_WORK_DIR", str(_REPO_ROOT / "brain" / "ml" / "data" / "para_rel"))
            os.environ.setdefault("PARAREL_RESULTS_DIR", str(_REPO_ROOT / "results" / "para_rel"))
            if str(_PACKAGE_DIR) not in sys.path:
                sys.path.append(str(_PACKAGE_DIR))
            from para_relevance_local import LocalParaRelevance

            _local_model = LocalParaRelevance(model_dir=str(model_dir))
            print(f"[para_relevance] local model loaded from {model_dir}")
        except Exception as exc:
            _local_load_failed = True
            print(f"[para_relevance] WARNING: local model unavailable, using Claude instead: {exc!r}")
        return _local_model


def _chapters_by_paragraph(batch: Batch) -> Dict[str, str]:
    """
    paragraph_id -> chapter title, from the headings visible in this batch and its
    context page. "" when no chapter heading is visible (the model allows that).
    """
    paragraphs = list(batch.context_paragraphs) + list(batch.paragraphs)
    # "Heading 1" means "chapter" only if deeper levels exist (PDFs mark every heading as 1).
    has_levels = any(p.style.startswith("Heading") and p.style != "Heading 1" for p in paragraphs)
    chapter, out = "", {}
    for p in paragraphs:
        text = p.text.strip()
        if p.style.startswith("Heading") and (
            _CHAPTER_RE.match(text) or (has_levels and p.style == "Heading 1")
        ):
            chapter = text
        out[p.paragraph_id] = chapter
    return out


def _check_local(model: Any, batch: Batch) -> List[Dict[str, Any]]:
    """Blocking; call through asyncio.to_thread."""
    paragraphs = [
        p for p in batch.paragraphs
        if p.heading_context and p.style == "Normal" and p.text.strip()
    ]
    if not paragraphs:
        return []

    chapters = _chapters_by_paragraph(batch)
    items = [
        {
            "paragraph": p.text,
            "heading": p.heading_context,
            "chapter": chapters.get(p.paragraph_id, ""),
        }
        for p in paragraphs
    ]

    result: List[Dict[str, Any]] = []
    with _infer_lock:
        scores = model.score_many(items)
        for p, s in zip(paragraphs, scores):
            if s["skipped"]:
                _counts["skipped"] += 1
            elif s["needs_review"]:
                _counts["needs_review"] += 1
            elif s["relevant"]:
                _counts["relevant"] += 1
            else:
                _counts["flagged"] += 1
                result.append(_local_issue(p, s))
        print(
            "[para_relevance] local running totals: "
            + " ".join(f"{k}={v}" for k, v in _counts.items())
        )
    return result


def _local_issue(p: Any, score: Dict[str, Any]) -> Dict[str, Any]:
    """Same keys as the Claude issues. Worded softly: flag precision is about 0.76."""
    reason = f"This paragraph may not belong under its heading \"{p.heading_context}\"."
    return {
        "function": "para_relevance",
        "type": "misplaced_paragraph",
        "severity": "minor",
        "paragraph_id": p.paragraph_id,
        "image_id": "",
        "page": p.page_number,
        "reason": reason,
        "suggestion": "Please check whether it fits this section, or would read better elsewhere.",
        "explanation": reason,
        "original": "",
        "current_heading": p.heading_context,
        "content_belongs_to": "",  # the local model does not suggest a target heading
        "text_preview": p.text[:120],
        "verdict": "misplaced",
        "confidence": round(float(score["confidence"]), 4),
    }


async def _check_with_claude(
    client: anthropic.AsyncAnthropic,
    batch: Batch,
) -> List[Dict[str, Any]]:
    """
    Check whether each paragraph belongs under its current heading.
    Only checks paragraphs that have a heading context and are body text.
    """
    # Filter to body paragraphs that have a heading context
    relevant = [
        p for p in batch.paragraphs
        if p.heading_context and p.style == "Normal" and len(p.text.split()) > 5
    ]
    if not relevant:
        return []

    paragraphs_payload = [
        {
            "paragraph_id": p.paragraph_id,
            "page": p.page_number,
            "current_heading": p.heading_context,
            "text": p.text[:500],
        }
        for p in relevant
    ]

    # Provide all headings in the batch as context
    all_headings = list(dict.fromkeys(
        p.heading_context for p in batch.paragraphs if p.heading_context
    ))

    prompt = f"""You are an academic document structure expert. For each paragraph below, determine whether it belongs under its current heading or if it should be placed under a different heading.

AVAILABLE HEADINGS IN THIS SECTION:
{json.dumps(all_headings, indent=2)}

PARAGRAPHS TO CHECK:
{json.dumps(paragraphs_payload, indent=2)}

For each paragraph that is MISPLACED (does not belong under its current heading), return:
- "paragraph_id": the paragraph_id
- "page": the page number
- "current_heading": the heading it is currently under
- "correct_heading": the heading it should be under
- "preview": first 100 characters of the paragraph text
- "reason": why it does not belong under the current heading

Only return issues for paragraphs that are clearly misplaced. Do not flag paragraphs that are borderline or ambiguous.

Return ONLY valid JSON. Do NOT return markdown. Do NOT wrap JSON inside code fences.

Return this exact structure:
{{"issues": [...]}}

If all paragraphs are correctly placed, return:
{{"issues": []}}

Return ONLY a valid JSON object. No markdown, no explanation, no code fences. Just the raw JSON."""

    try:
        response = await client.messages.create(
            model=ANALYSIS_MODEL,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = response.content[0].text
        parsed = _safe_parse(raw)
        issues = parsed.get("issues", [])

        result = []
        for iss in issues:
            result.append({
                "function": "para_relevance",
                "type": "misplaced_paragraph",
                "severity": "major",
                "paragraph_id": iss.get("paragraph_id", ""),
                "image_id": "",
                "page": iss.get("page", 0),
                "reason": iss.get("reason", ""),
                "suggestion": f"Move this paragraph to the \"{iss.get('correct_heading', '')}\" section.",
                "explanation": iss.get("reason", ""),
                "original": "",
                "current_heading": iss.get("current_heading", ""),
                "content_belongs_to": iss.get("correct_heading", ""),
                "text_preview": iss.get("preview", "")[:120],
                "verdict": "misplaced",
                "confidence": 0,
            })
        return result
    except Exception as exc:
        print(f"[para_relevance] error: {exc}")
        return []


def _safe_parse(text: str) -> dict:
    cleaned = re.sub(r"```(?:json)?\s*", "", text).strip().rstrip("`")
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return {"issues": [], "error": True}
