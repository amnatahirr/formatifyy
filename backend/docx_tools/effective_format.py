"""
effective_format.py — the formatting Word actually shows for a paragraph.

Used by the parser to attach real font / size / alignment / spacing to every
ParagraphBlock, so the local formatting checker (functions/formatting_local.py)
can compare them with the template without any LLM.

Resolution order is Word's: direct formatting -> paragraph style chain ->
document defaults (theme fonts included), via docx_tools.review_format.FormatResolver.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from docx.oxml.ns import qn


def make_resolver(doc) -> Optional[Any]:
    """FormatResolver for a python-docx Document, or None if it cannot be built."""
    try:
        from docx_tools.review_format import FormatResolver

        return FormatResolver(doc)
    except Exception as exc:  # never break parsing over this
        print(f"[effective_format] resolver unavailable: {exc}")
        return None


def _spacing(resolver, p_el) -> Dict[str, Optional[float]]:
    """Line spacing (multiple of single) and space before/after (pt)."""
    sources = resolver._ppr_sources(p_el)

    def attr(name: str):
        def getter(ppr):
            sp = ppr.find(qn("w:spacing"))
            if sp is None:
                return None
            return sp.get(qn(name))
        return getter

    def to_float(v) -> Optional[float]:
        try:
            return float(v) if v is not None else None
        except ValueError:
            return None

    line = to_float(resolver._first(sources, attr("w:line")))
    rule = (resolver._first(sources, attr("w:lineRule")) or "auto").lower()
    before = to_float(resolver._first(sources, attr("w:before")))
    after = to_float(resolver._first(sources, attr("w:after")))

    line_spacing: Optional[float]
    if line is None:
        line_spacing = 1.0  # Word default: single
    elif rule == "auto":
        line_spacing = round(line / 240.0, 2)
    else:
        line_spacing = None  # exact / at-least spacing in points: not comparable
    return {
        "line_spacing": line_spacing,
        "space_before": round(before / 20.0, 1) if before is not None else 0.0,
        "space_after": round(after / 20.0, 1) if after is not None else 0.0,
    }


def _has_numbering(resolver, p_el) -> bool:
    """True when the paragraph is a real Word list item (numPr direct or via style)."""
    def getter(ppr):
        num = ppr.find(qn("w:numPr"))
        if num is None:
            return None
        num_id = num.find(qn("w:numId"))
        return num_id is not None and (num_id.get(qn("w:val")) or "0") != "0"

    return bool(resolver._first(resolver._ppr_sources(p_el), getter))


def effective_paragraph_format(resolver, p_el) -> Dict[str, Any]:
    """
    {font_name, font_size, bold, italic, alignment, line_spacing,
     space_before, space_after, is_list}. Any value may be None if unknown.
    """
    props, _runs = resolver.paragraph_format(p_el)
    out: Dict[str, Any] = {
        "font_name": props.get("font_name"),
        "font_size": props.get("font_size"),
        "bold": props.get("is_bold"),
        "italic": props.get("is_italic"),
        "alignment": resolver.alignment(p_el) or "left",  # Word default: left
        "is_list": _has_numbering(resolver, p_el),
    }
    out.update(_spacing(resolver, p_el))
    return out
