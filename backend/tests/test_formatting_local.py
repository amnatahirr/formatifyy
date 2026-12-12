"""Tests for the LLM-free formatting check (functions/formatting_local.py)."""

from __future__ import annotations

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

from functions import formatting_local as fl
from models import Batch, ParagraphBlock

TEMPLATE = {
    "name": "Test",
    "markdown_rules": "",
    "formatting_rules": {
        "body_font": "Times New Roman",
        "body_size": 12,
        "body_line_spacing": 1.5,
        "body_justified": True,
    },
}


def _p(i: int, text: str, heading: str = "", **fmt) -> ParagraphBlock:
    base = dict(
        fmt_font="Times New Roman", fmt_size=12.0, fmt_bold=False, fmt_italic=False,
        fmt_align="justify", fmt_line_spacing=1.5, fmt_space_before=0.0,
        fmt_space_after=0.0, fmt_is_list=False,
    )
    base.update(fmt)
    return ParagraphBlock(
        paragraph_id=f"p{i}", page_number=1, text=text, heading_context=heading,
        style="Normal", style_name="Normal", **base,
    )


def _run(paragraphs, template=TEMPLATE):
    batch = Batch(batch_index=0, page_start=1, page_end=1, paragraphs=paragraphs)
    return asyncio.run(fl.check_formatting_local(None, batch, template))


BODY = "This chapter explains how the proposed system was designed and evaluated in detail."


def test_correct_body_has_no_issues():
    assert _run([_p(0, BODY), _p(1, BODY)]) == []


def test_wrong_font_size_alignment_spacing_reported():
    res = _run([_p(0, BODY, fmt_font="Calibri", fmt_size=11.0, fmt_align="left", fmt_line_spacing=1.0)])
    types = {r["type"] for r in res}
    assert types == {"font", "spacing", "alignment"}
    font = next(r for r in res if r["type"] == "font")
    assert "Calibri" in font["reason"] and font["severity"] == "major"
    assert all(r["_compliance_score"] == 0 for r in res)
    assert all(r["source"] == "local_formatting" for r in res)


def test_rules_not_in_template_are_not_enforced():
    template = {"name": "T", "formatting_rules": {"body_font": "Times New Roman"}}
    res = _run([_p(0, BODY, fmt_size=9.0, fmt_align="left", fmt_line_spacing=1.0)], template)
    assert res == []


def test_short_lines_captions_and_pdf_paragraphs_are_skipped():
    res = _run([
        _p(0, "Figure 3: System architecture of the proposed approach", fmt_font="Arial"),
        _p(1, "Short label", fmt_font="Arial"),
        _p(2, BODY, fmt_font=None, fmt_size=None),  # PDF: no real formatting data
    ])
    assert res == []


def test_label_colon_list_accepted_under_list_heading():
    items = [
        _p(0, "Accuracy: Results are checked against the template.", "Objectives"),
        _p(1, "Speed: Reports are processed in seconds.", "Objectives"),
    ]
    res = _run(items)
    assert any(r["type"] == "missing_bullets" for r in res)


def test_architecture_prose_with_colons_is_not_a_list():
    long = (
        "Students use the mobile application to upload their report, see every "
        "issue grouped by category and apply the suggested fixes one by one."
    )
    items = [
        _p(0, f"Frontend (Flutter App): {long}", "System Architecture"),
        _p(1, f"Backend (FastAPI Server): {long}", "System Architecture"),
        _p(2, f"Database (SQLite Store): {long}", "System Architecture"),
    ]
    res = _run(items)
    assert not any(r["type"] in ("missing_bullets", "list_formatting") for r in res)


def test_engine_local_routes_check_formatting_without_client(monkeypatch):
    import engine
    from functions import formatting

    monkeypatch.setattr(engine, "ENGINE", "local")
    batch = Batch(batch_index=0, page_start=1, page_end=1,
                  paragraphs=[_p(0, BODY, fmt_font="Calibri")])
    # client=None: any Claude call would raise
    res = asyncio.run(formatting.check_formatting(None, batch, TEMPLATE))
    assert [r["type"] for r in res] == ["font"]


def test_parser_reads_effective_formatting(tmp_path):
    from pipeline.parser import parse_file

    doc = Document()
    para = doc.add_paragraph(BODY)
    para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    para.paragraph_format.line_spacing = 1.5
    para.paragraph_format.space_after = Pt(6)
    run = para.runs[0]
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    path = tmp_path / "fmt.docx"
    doc.save(path)

    block = next(p for p in parse_file(str(path), "fmt.docx").paragraphs if p.text)
    assert block.fmt_font == "Times New Roman"
    assert block.fmt_size == 12.0
    assert block.fmt_align == "justify"
    assert block.fmt_line_spacing == 1.5
    assert block.fmt_space_after == 6.0
    assert block.fmt_is_list is False
