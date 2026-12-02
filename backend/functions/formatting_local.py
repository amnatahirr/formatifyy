"""
functions/formatting_local.py — formatting compliance check WITHOUT an LLM.

Used instead of the Claude audit in functions/formatting.py when ENGINE=local.
Returns issues in exactly the same shape as the LLM path, so the aggregator,
"Apply All" and the app need no changes.

What it checks
--------------
1. Lists
   * high-confidence groups (infinitive / gerund / markers / trigger lines /
     list-section headings) from docx_tools.list_detection — same as before;
   * ambiguous "Label: explanation" groups, which used to need Claude, are
     accepted or rejected by the rules in `_accept_candidate_group`.
2. Font / spacing / alignment
   The parser attaches each paragraph's REAL formatting (fmt_* fields, resolved
   the way Word does: direct -> style -> defaults). Those values are compared
   with the template rules (parsed by the same function the exporter uses).
   Only rules the admin explicitly set in the template are enforced, so a
   template that says nothing about spacing never produces spacing issues.

Compliance score = % of checked paragraphs with no font/spacing/alignment issue.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

from models import Batch, ParagraphBlock

# Tolerances
_SIZE_TOL_PT = 0.5        # font size
_LINE_TOL = 0.1           # line spacing (multiple)
_GAP_TOL_PT = 1.5         # space before / after
_MIN_BODY_WORDS = 4       # shorter lines are labels / titles, not body text

_CAPTION_RE = re.compile(r"^\s*(figure|fig\.?|table|chart|diagram|listing)\s*\d", re.I)
_LABEL_SPLIT_RE = re.compile(r"\s*[:–—-]\s+")


def _wc(text: str) -> int:
    return len((text or "").split())


def _norm_font(name: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (name or "")).strip().lower()


# ─────────────────────────────────────────────────────────────────────────────
# Template rules
# ─────────────────────────────────────────────────────────────────────────────

def _template_rules(template: Union[str, Dict[str, Any], None]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """(parsed styles as the exporter sees them, explicit admin rules dict)."""
    from docx_tools.reformatter import parse_template_styles

    explicit: Dict[str, Any] = {}
    rules_input: Union[str, Dict[str, Any]] = ""
    if isinstance(template, dict):
        fr = template.get("formatting_rules")
        if isinstance(fr, dict) and fr:
            explicit = fr
            rules_input = fr
        else:
            rules_input = template.get("markdown_rules") or ""
    elif isinstance(template, str):
        rules_input = template
    styles = parse_template_styles(rules_input) if rules_input else {}
    return styles, explicit


# ─────────────────────────────────────────────────────────────────────────────
# Lists
# ─────────────────────────────────────────────────────────────────────────────

def _accept_candidate_group(group, para_by_pid: Dict[str, ParagraphBlock]) -> bool:
    """
    Decide an ambiguous list group (mostly "Label: explanation") without an LLM.

    A real list: 2+ short parallel items with short labels, under a list-type
    heading (Objectives, Features, Requirements, ...) — or, without such a
    heading, 3+ items that are all short.
    Prose that merely contains colons ("Frontend (App): Students use the app to
    upload ... and the server ...") is rejected: long items or long labels.
    """
    from docx_tools.list_detection import is_list_context_heading

    items = list(group.items or [])
    if len(items) < 2:
        return False
    words = [_wc(i.text) for i in items]
    labels = [_LABEL_SPLIT_RE.split(i.text.strip(), maxsplit=1)[0] for i in items]
    label_words = [_wc(l) for l in labels]

    if max(words) > 45 or max(label_words) > 5:
        return False

    first = para_by_pid.get(items[0].paragraph_id)
    heading = first.heading_context if first is not None else ""
    if is_list_context_heading(heading):
        return True

    avg = sum(words) / len(words)
    # "Component (tech): long description" blocks read as prose, not a list
    if any("(" in l for l in labels) and avg > 15:
        return False
    return len(items) >= 3 and avg <= 25


def _list_issues(paragraphs: Sequence[ParagraphBlock]) -> Tuple[List[Dict[str, Any]], set]:
    from docx_tools.list_detection import (
        HIGH_CONFIDENCE_DETECTIONS,
        detect_list_groups,
        list_groups_to_issues,
    )

    para_by_pid = {p.paragraph_id: p for p in paragraphs}
    groups = detect_list_groups(paragraphs)
    keep = []
    for g in groups:
        if (g.detection or "").lower() in HIGH_CONFIDENCE_DETECTIONS:
            keep.append(g)
        elif _accept_candidate_group(g, para_by_pid):
            keep.append(g)
    if groups:
        print(
            f"[formatting_local] lists: {len(groups)} group(s) found, "
            f"{len(keep)} kept"
        )
    list_pids = {pid for g in keep for pid in g.paragraph_ids}
    return list_groups_to_issues(keep, issue_prefix="list_local"), list_pids


# ─────────────────────────────────────────────────────────────────────────────
# Font / spacing / alignment
# ─────────────────────────────────────────────────────────────────────────────

def _role(p: ParagraphBlock, level: Optional[int], list_pids: set) -> Optional[str]:
    """'heading1'..'heading3', 'body', or None (= not checked)."""
    if p.fmt_font is None and p.fmt_size is None:
        return None  # no real formatting data (PDF / TXT)
    text = (p.text or "").strip()
    if not text:
        return None
    if level:
        return f"heading{level}" if 1 <= int(level) <= 3 else None
    style_name = (p.style_name or "").lower()
    if (
        p.style != "Normal"
        or p.fmt_is_list
        or p.paragraph_id in list_pids
        or style_name.startswith("toc")
        or "caption" in style_name
        or _CAPTION_RE.match(text)
        or _wc(text) < _MIN_BODY_WORDS
    ):
        return None
    return "body"


def _check_paragraph(
    p: ParagraphBlock, role: str, styles: Dict[str, Any], explicit: Dict[str, Any]
) -> List[Tuple[str, str, str]]:
    """List of (issue_type, severity, problem) for one paragraph."""
    spec = styles.get(role) or {}
    has = lambda key: f"{role}_{key}" in explicit  # noqa: E731
    label = "Body text" if role == "body" else f"Heading {role[-1]}"

    font_problems: List[str] = []
    severity = "minor"
    if has("font") and p.fmt_font and _norm_font(p.fmt_font) != _norm_font(spec.get("font")):
        font_problems.append(f"font is {p.fmt_font}, template requires {spec.get('font')}")
        severity = "major"
    if has("size") and p.fmt_size is not None and spec.get("size") is not None:
        if abs(float(p.fmt_size) - float(spec["size"])) > _SIZE_TOL_PT:
            font_problems.append(f"size is {p.fmt_size:g}pt, template requires {spec['size']}pt")
            severity = "major"
    if role != "body":
        if has("bold") and p.fmt_bold is not None and bool(p.fmt_bold) != bool(spec.get("bold")):
            font_problems.append("should be bold" if spec.get("bold") else "should not be bold")
        if has("italic") and p.fmt_italic is not None and bool(p.fmt_italic) != bool(spec.get("italic")):
            font_problems.append("should be italic" if spec.get("italic") else "should not be italic")

    spacing_problems: List[str] = []
    if has("line_spacing") and p.fmt_line_spacing is not None and spec.get("line_spacing") is not None:
        if abs(float(p.fmt_line_spacing) - float(spec["line_spacing"])) > _LINE_TOL:
            spacing_problems.append(
                f"line spacing is {p.fmt_line_spacing:g}, template requires {float(spec['line_spacing']):g}"
            )
    for key, field_value, name in (
        ("space_before", p.fmt_space_before, "space before"),
        ("space_after", p.fmt_space_after, "space after"),
    ):
        if has(key) and field_value is not None and spec.get(key) is not None:
            if abs(float(field_value) - float(spec[key])) > _GAP_TOL_PT:
                spacing_problems.append(
                    f"{name} is {field_value:g}pt, template requires {float(spec[key]):g}pt"
                )

    align_problem = ""
    if role == "body" and "body_justified" in explicit and p.fmt_align:
        want = "justify" if explicit.get("body_justified") else "left"
        if p.fmt_align != want:
            align_problem = f"alignment is {p.fmt_align}, template requires {want}"

    out: List[Tuple[str, str, str]] = []
    if font_problems:
        out.append(("font", severity, f"{label}: " + "; ".join(font_problems)))
    if spacing_problems:
        out.append(("spacing", "minor", f"{label}: " + "; ".join(spacing_problems)))
    if align_problem:
        out.append(("alignment", "minor", f"{label}: {align_problem}"))
    return out


_FIX_TEXT = {
    "font": "Apply the template font settings to this paragraph",
    "spacing": "Apply the template line and paragraph spacing to this paragraph",
    "alignment": "Apply the template alignment to this paragraph",
}


# ─────────────────────────────────────────────────────────────────────────────
# Main check (same signature/output as functions.formatting.check_formatting)
# ─────────────────────────────────────────────────────────────────────────────

async def check_formatting_local(
    client: Any,
    batch: Batch,
    template: Union[str, Dict[str, Any]],
    outline: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    if not batch.paragraphs:
        return []

    list_issues, list_pids = _list_issues(batch.paragraphs)
    styles, explicit = _template_rules(template)

    lvl_by_pid = {
        getattr(r, "paragraph_id", None): getattr(r, "expected_level", None)
        for r in (outline or {}).get("headings", [])
    }

    checked = 0
    bad = 0
    found: List[Tuple[ParagraphBlock, str, str, str]] = []
    if styles and explicit:
        for p in batch.paragraphs:
            role = _role(p, lvl_by_pid.get(p.paragraph_id), list_pids)
            if role is None:
                continue
            checked += 1
            problems = _check_paragraph(p, role, styles, explicit)
            if problems:
                bad += 1
                found.extend((p, t, s, msg) for t, s, msg in problems)

    score = int(round(100.0 * (checked - bad) / checked)) if checked else 100

    result: List[Dict[str, Any]] = []
    for det in list_issues:
        result.append({
            "function": "formatting",
            "type": det.get("type", "list_formatting"),
            "severity": det.get("severity", "minor"),
            "paragraph_id": det.get("paragraph_id", ""),
            "image_id": "",
            "page": 0,
            "reason": det.get("reason", ""),
            "suggestion": det.get("suggestion", ""),
            "explanation": det.get("reason", ""),
            "original": det.get("original", ""),
            "heading_level": 0,
            "current_heading": "",
            "content_belongs_to": "",
            "text_preview": (det.get("original") or det.get("reason") or "")[:120],
            "verdict": "",
            "confidence": score,
            "source": "list_detection_prepass",
            "list_detection": det.get("list_detection", ""),
            "para_indices": det.get("para_indices") or [],
            "fix_type": det.get("fix_type"),
            "fix_details": det.get("fix_details"),
            "issue_id": det.get("issue_id"),
            "_compliance_score": score,
        })

    for p, itype, severity, problem in found:
        result.append({
            "function": "formatting",
            "type": itype,
            "severity": severity,
            "paragraph_id": p.paragraph_id,
            "image_id": "",
            "page": p.page_number,
            "reason": problem,
            "suggestion": _FIX_TEXT[itype],
            "explanation": problem,
            "original": p.text,
            "heading_level": 0,
            "current_heading": "",
            "content_belongs_to": "",
            "text_preview": (p.text or "")[:120],
            "verdict": "",
            "confidence": score,
            "source": "local_formatting",
            "_compliance_score": score,
        })

    print(
        f"[formatting_local] batch {batch.batch_index}: checked {checked} paragraph(s), "
        f"{bad} with font/spacing/alignment issues, {len(list_issues)} list issue(s), "
        f"score {score}%"
    )
    return result
