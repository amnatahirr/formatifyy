"""Verification for documents that bring their own cover (frontmatter/own_pages.py).

Runs the real upload -> apply-all (tables, images, lists) -> save/export path in a
temporary folder. No server, no API, and not the real database: main.py creates its
database in the current directory, so we change into the temporary folder first.
Run from backend/:  python manual_checks/test_own_cover.py
"""
import asyncio
import base64
import contextlib
import io
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]  # backend/ (this file is in backend/manual_checks/)
FOLDER = tempfile.mkdtemp(prefix="own_cover_")
os.chdir(FOLDER)
sys.path.insert(0, str(BACKEND))

from docx import Document  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Inches  # noqa: E402
from lxml import etree  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import main  # noqa: E402
    import frontmatter.frontmatter_apply as fa  # noqa: E402
    from docx_tools.docx_fields import repair_list_anchors_in_file  # noqa: E402
    from frontmatter.own_pages import body_for_analysis, detect_own_pages, resolve_own_pages  # noqa: E402
    from missing_sections import detect_missing_sections  # noqa: E402
    from services.list_of_figures_service import regenerate_list_of_figures  # noqa: E402
    from models import FrontmatterContext  # noqa: E402
    from pipeline.parser import parse_file  # noqa: E402

fa.build_frontmatter_context = lambda *_a, **_k: FrontmatterContext()

RULES = {"include_toc": True, "include_lof": True, "include_lot": True}
TMPL = {"formatting_rules": RULES, "required_sections": ["Abstract", "Introduction", "Design"]}
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhWpq0QAAAABJRU5ErkJggg==")
PROSE = "The system lets students upload their reports and receive feedback on formatting rules. " * 3
LIST_TITLES = {"toc": "table of contents", "lof": "list of figures", "lot": "list of tables"}


# ── Documents ────────────────────────────────────────────────────────────────

def cover_lines(d, extra=()):
    for text in ["COMSATS University Islamabad", "Department of Computer Science",
                 "Final Year Project Proposal", "Smart Report Formatter", "Submitted by:",
                 "Ali Khan SP23-BSE-001", "Supervisor: Dr. Sara Ahmed", "Session 2023-2027", *extra]:
        d.add_paragraph(text).alignment = WD_ALIGN_PARAGRAPH.CENTER


def cover(d):
    cover_lines(d)
    d.add_page_break()


def info_body(d, title):
    d.add_paragraph(title)
    t = d.add_table(rows=3, cols=2)
    for row, (k, v) in zip(t.rows, [("Project Title", "Smart Report Formatter"),
                                    ("Group Members", "Ali Khan"), ("Supervisor", "Dr. Sara Ahmed")]):
        row.cells[0].text, row.cells[1].text = k, v


def info(d):
    info_body(d, "Project Description")
    d.add_page_break()


def abstract(d):
    d.add_heading("Abstract", level=1)
    d.add_paragraph("This report presents a formatting assistant. " * 4)
    d.add_page_break()


def _field_char(p, kind):
    mark = OxmlElement("w:fldChar")
    mark.set(qn("w:fldCharType"), kind)
    p.add_run()._r.append(mark)


def own_toc(d):
    d.add_paragraph("Table of Contents")
    p = d.add_paragraph()
    _field_char(p, "begin")
    code = OxmlElement("w:instrText")
    code.text = 'TOC \\o "1-3" \\h'
    p.add_run()._r.append(code)
    _field_char(p, "separate")
    p.add_run("Introduction\t5")
    d.add_paragraph("Design\t7")
    _field_char(d.add_paragraph(), "end")
    d.add_page_break()


def own_lof(d):
    d.add_paragraph("List of Figures")
    d.add_paragraph("Figure 1: Architecture ........ 7")
    d.add_page_break()


def chapters(d):
    d.add_heading("Introduction", level=1)
    d.add_paragraph(PROSE)
    d.add_heading("Design", level=1)
    d.add_paragraph(PROSE)
    d.add_paragraph().add_run().add_picture(io.BytesIO(PNG), width=Inches(2))
    d.add_paragraph("Figure 1: Architecture")
    d.add_paragraph("Table 1: Tools")
    t = d.add_table(rows=2, cols=2)
    t.rows[0].cells[0].text, t.rows[1].cells[0].text = "Tool", "Python"


def no_breaks(d):
    """Like the real report: no manual page breaks at all, and a date on the cover."""
    cover_lines(d, extra=["01 May 2026"])
    info_body(d, "Project Registration")
    d.add_heading("Abstract:", level=1)
    d.add_paragraph("This report presents a formatting assistant. " * 4)
    d.add_paragraph("1. Admin Module: manages the formatting templates.")


def short_intro(d):
    d.add_heading("Chapter 1: Introduction", level=1)
    d.add_paragraph("This project is a Final Year Project at COMSATS University.")
    d.add_page_break()
    d.add_heading("Chapter 2: Design", level=1)
    d.add_paragraph(PROSE)


def acknowledgement(d):
    d.add_heading("Acknowledgement", level=1)
    d.add_paragraph("We thank our supervisor and our families for their steady support. " * 2)
    d.add_page_break()


def declaration(d):
    d.add_heading("Declaration", level=1)
    d.add_paragraph("We declare that this work is our own.")
    d.add_page_break()


def numbered_headings(d):
    """Heading 1 is auto-numbered in the style itself, and a front page uses it."""
    p_pr = d.styles["Heading 1"].element.get_or_add_pPr()
    num_pr = p_pr.get_or_add_numPr()
    num_pr.get_or_add_numId().val = 1
    d.add_heading("Declaration", level=1)
    d.add_paragraph("We declare that this work is our own.")
    d.add_page_break()


# name: (parts, own_cover, own_info, lists the author already has)
CASES = {
    "a": ((cover, info, abstract, own_toc, own_lof, chapters), True, True, {"toc", "lof"}),
    "b": ((cover, abstract, chapters), True, False, set()),
    "c": ((cover, chapters), True, False, set()),
    "e": ((no_breaks, chapters), True, True, set()),
    "g": ((cover, abstract, acknowledgement, own_toc, chapters), True, False, {"toc"}),
    "h": ((cover, numbered_headings, abstract, chapters), True, False, set()),
    "i": ((cover, info, declaration, acknowledgement, abstract, chapters), True, True, set()),
    "d": ((chapters,), False, False, set()),
    "f": ((short_intro,), False, False, set()),
}


# ── Helpers ──────────────────────────────────────────────────────────────────

def text_of(el):
    return " ".join("".join(t.text or "" for t in el.iter(qn("w:t"))).split())


def elements(path):
    return [e for e in Document(path).element.body.iterchildren() if e.tag != qn("w:sectPr")]


def xml(el):
    """Element XML without bookmarks (our markers are the only addition allowed)."""
    return re.sub(rb"<w:bookmark(Start|End)\b[^>]*/>", b"", etree.tostring(el))


def plain(text):
    """'1. Introduction' / 'Abstract:' -> 'Introduction' / 'Abstract'."""
    return re.sub(r"^1\. |:$", "", text)


def heading_index(els, name):
    return next((i for i, e in enumerate(els)
                 if re.fullmatch(rf"(1\. )?{name}:?", text_of(e)) and e.tag == qn("w:p")
                 and "Heading" in etree.tostring(e).decode()), None)


def own_blocks(before):
    """Source blocks that are the author's own: before processing starts, plus own parts after it."""
    chapter = heading_index(before, "Introduction")
    start = heading_index(before, "Abstract")
    start = chapter if start is None else start
    held, inside = list(range(start)), False
    for i in range(start, chapter):
        inside = inside or text_of(before[i]) in ("Acknowledgement", "Table of Contents", "List of Figures")
        if inside:
            held.append(i)
    return held, start


def positions_of(blocks_xml, after):
    """Where each block reappears in the output, in order; None when changed or moved."""
    found, at = [], 0
    for wanted in blocks_xml:
        at = next((j for j in range(at, len(after)) if after[j] == wanted), None)
        if at is None:
            return None
        found.append(at)
        at += 1
    return found


def intro_index(els):
    return next(i for i, e in enumerate(els)
                if re.fullmatch(r"(1\. )?Introduction", text_of(e)) and e.tag == qn("w:p"))


def list_positions(els, kind):
    return [i for i, e in enumerate(els)
            for p in e.iter(qn("w:p")) if text_of(p).lower() == LIST_TITLES[kind]]


results = []


def check(label, ok):
    results.append(bool(ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}")


# ── The full path ────────────────────────────────────────────────────────────

async def run_path(doc):
    work = main._ensure_formatted_working_copy(doc, TMPL, force_rebuild=True)
    main.apply_template_reformat(work, RULES, TMPL["required_sections"])
    for step in ("tables", "images"):
        out = os.path.join(main.OUTPUT_DIR, f"{step}_{doc['id']}.docx")
        if step == "tables":
            main.run_table_formatting_pipeline(work, out, RULES)
        else:
            await main.format_document_images(work, out, None, RULES)
        shutil.copy2(out, work)
    for _ in range(2):  # apply-all, then "generate lists" again
        main.generate_document_lists(work, RULES, TMPL["required_sections"],
                                     include_toc=True, include_lot=True, include_lof=True)
    repair_list_anchors_in_file(work)
    main.get_template_by_id = lambda *_a: TMPL
    return work, main._prepare_formatted_docx(doc, doc["id"])  # save-formatted / export


def verify(doc_id, name):
    parts, want_cover, want_info, own_lists = CASES[name]
    print(f"\n=== case ({name}) ===")
    source = os.path.join(FOLDER, f"{name}.docx")
    d = Document()
    for part in parts:
        part(d)
    d.save(source)

    own = detect_own_pages(source)
    print(f"  own_cover={own.own_cover} own_info={own.own_info} content_start={own.content_start}")
    check("detection", (own.own_cover, own.own_info) == (want_cover, want_info))

    log = io.StringIO()
    doc = {"id": doc_id, "file_path": source, "filename": f"{name}.docx", "template_id": 1}
    with contextlib.redirect_stdout(log):
        work, export = asyncio.run(run_path(doc))
    before, after = elements(source), elements(export)
    every_text = [text_of(e) for e in after]

    if not want_cover:
        names = {b.get(qn("w:name")) for b in Document(export).element.body.iter(qn("w:bookmarkStart"))}
        check("no own-cover bookmarks", not names & {"_FormatifyOwnCover", "_FormatifyGenLists"})
        if name == "d":
            check("old behaviour: admin cover/info generated in front",
                  "FORMATIFY" in every_text[0] and "Project Details" in every_text)
        return

    paragraphs = Document(source).paragraphs
    has_abstract = heading_index(before, "Abstract") is not None
    first = "Abstract" if has_abstract else "Introduction"
    check(f"content_start is {first}", plain(paragraphs[own.content_start].text) == first)
    check("cover is still the first block", every_text[0] == "COMSATS University Islamabad")
    held, begin = own_blocks(before)
    after_xml = [xml(e) for e in after]
    where = positions_of([xml(before[i]) for i in held], after_xml)
    check(f"all {len(held)} own front-matter blocks unchanged and in order", where is not None)
    check("cover / info XML unchanged at the very top", after_xml[:begin] == [xml(e) for e in before[:begin]])
    check("nothing generated for cover / info page",
          "FORMATIFY" not in every_text[0] and "Project Details" not in every_text)
    start_at = heading_index(after, first)  # content_start in the output
    chapter = intro_index(after)
    if has_abstract:
        check("the Abstract is formatted",
              xml(before[heading_index(before, "Abstract") + 1]) != after_xml[start_at + 1])
    generated = [k for k in ("toc", "lof", "lot") if k not in own_lists]
    for kind, title in LIST_TITLES.items():
        found = list_positions(after, kind)
        if kind in own_lists:
            check(f"one {title}: the author's own", len(found) == 1 and found[0] < chapter)
        else:
            # begin = number of leading blocks that are the author's (cover, info, declaration ...)
            check(f"one {title}, before the {first}, after cover / info / declaration",
                  len(found) == 1 and begin <= found[0] < start_at)
    order = [list_positions(after, k)[0] for k in generated]
    check("generated lists ordered TOC, figures, tables", order == sorted(order))
    check("no list before the cover or between cover and info page",
          all(p >= begin for k in generated for p in list_positions(after, k)))
    between_blocks = after[min(order):start_at]
    check(f"nothing but the generated lists directly before the {first}",
          not any(x in " ".join(text_of(e) for e in between_blocks)
                  for x in ("We thank", "We declare", "formatting assistant", "lets students")))
    check("chapter numbering starts at the Introduction", every_text[chapter] == "1. Introduction")

    model = parse_file(work, "x.docx")
    with contextlib.redirect_stdout(log):
        body = body_for_analysis(model, work, doc_id=name)
    analysed = [p.text for p in body.paragraphs]
    check(f"analysis starts at {first}", first in analysed[0])
    check("author's own parts and lists are not analysed",
          not any(x in " ".join(analysed) for x in
                  ("We thank", "We declare", "Table of Contents", "Dr. Sara", "Figure 1: Architecture ....")))
    pages = {p.paragraph_id: p.page_number for p in model.paragraphs}
    check("page numbers not shifted", all(pages[p.paragraph_id] == p.page_number for p in body.paragraphs))
    marked = resolve_own_pages(work)
    check("content_start is kept in the working copy",
          plain(Document(work).paragraphs[marked.content_start].text) == first)
    check("log names content_start and its type",
          f"type={first.lower()}" in log.getvalue() and "content_start=block" in log.getvalue())
    missing = [m["name"] for m in detect_missing_sections(work, TMPL["required_sections"])["missing"]]
    check(f"nothing present is reported missing {missing}",
          not set(missing) & ({"Introduction", "Design"} | ({"Abstract"} if has_abstract else set())))
    if name == "h":
        out = Document(export)
        check("Heading 1 style keeps its numbering (front matter uses it)",
              out.styles["Heading 1"].element.find(f"{qn('w:pPr')}/{qn('w:numPr')}") is not None)
        numbers = [p._p.find(f"{qn('w:pPr')}/{qn('w:numPr')}/{qn('w:numId')}")
                   for p in out.paragraphs if p.text in ("Abstract", "1. Introduction", "2. Design")
                   and p.style.name == "Heading 1"]
        check("processed headings have that numbering switched off",
              numbers and all(n is not None and n.get(qn("w:val")) == "0" for n in numbers))
    if name == "i":
        # the Tables tool and the image tool on their own must keep the order
        shutil.copy2(work, "tools.docx")
        with contextlib.redirect_stdout(log):
            tools = Document("tools.docx")
            regenerate_list_of_figures(tools, [], {"include_lof": True})
            tools.save("tools.docx")
            main.run_table_formatting_pipeline("tools.docx", "tools_out.docx", RULES)
        els = elements("tools_out.docx")
        found = [list_positions(els, k) for k in ("toc", "lof", "lot")]
        check("single list tools: still one of each, ordered, before the Abstract",
              all(len(f) == 1 for f in found) and found == sorted(found)
              and found[-1][0] < heading_index(els, "Abstract"))
    if not want_info:
        check("log: info page not generated", "info page not present, not generated" in log.getvalue())
    for line in log.getvalue().splitlines():
        if line.startswith(f"[frontmatter] doc={name}"):
            print("  " + line)


if __name__ == "__main__":
    for i, case in enumerate(CASES, start=1):
        verify(i, case)
    print(f"\n{sum(results)}/{len(results)} checks passed")
    print("ALL PASSED" if all(results) else "SOME CHECKS FAILED")
    sys.exit(0 if all(results) else 1)
