"""
own_pages.py — Keep a document's OWN cover / project-description pages.

Deterministic (no API call), DOCX only, and conservative: when unsure the page is
NOT treated as a cover, and the existing frontmatter path runs unchanged.

One anchor, content_start: the first Abstract, Executive Summary, Introduction or
Chapter 1 after the cover / info pages (whichever comes first), else the first
numbered Heading 1. Formatting and checks begin there, and generated TOC / list of
figures / list of tables are inserted directly before it.

The author's front matter is everything before content_start, plus their own
declaration / acknowledgement / contents lists that come after it and before the
chapters. It is stored in the working copy as bookmarks (``_FormatifyBodyStart``
on content_start, ``_FormatifyKeepStartN`` / ``_FormatifyKeepEndN``), so every
later step reads the same answer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, List, Optional

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

OWN_COVER_BOOKMARK = "_FormatifyOwnCover"
OWN_INFO_BOOKMARK = "_FormatifyOwnInfo"
# First element of the lists WE inserted between the author's front matter and chapter 1
GENERATED_LISTS_BOOKMARK = "_FormatifyGenLists"
KEEP_START = "_FormatifyKeepStart"
KEEP_END = "_FormatifyKeepEnd"

# Detection thresholds
_COVER_MAX_WORDS = 180
_COVER_MAX_PARA_WORDS = 60
_COVER_MIN_SIGNALS = 2
_INFO_MAX_WORDS = 350
_INFO_MIN_LABELS = 3
_INFO_TITLED_MAX_WORDS = 900  # a titled registration form has long option tables


@dataclass
class OwnPages:
    own_cover: bool = False
    own_info: bool = False
    content_start: int = 0  # pN of the content_start paragraph; 0 = not found
    start_index: int = 0       # first paragraph index that may be processed / restyled


# ── Text helpers ─────────────────────────────────────────────────────────────

_ORG_RE = re.compile(r"\b(university|institute|college|department\s+of|faculty\s+of)\b", re.I)
_DEGREE_RE = re.compile(
    r"\b(final\s+year\s+project|fyp|project\s+(proposal|report)|proposal|thesis|dissertation|"
    r"in\s+partial\s+fulfil+ment|submitted\s+in\s+partial|bachelor|bscs|degree)\b", re.I)
_PEOPLE_RE = re.compile(
    r"\b(submitted\s+(by|to)|supervisor|supervised\s+by|group\s+members?|presented\s+by)\b", re.I)
_REG_RE = re.compile(
    r"\b([A-Z]{2,4}\d{2}[-/][A-Z]{2,4}[-/]\d{2,4}|\d{4}[-/][A-Z]{2,4}[-/]\d{2,4}|"
    r"registration\s*(no|number|#)|reg\.?\s*(no|#))", re.I)
_SESSION_RE = re.compile(r"\b(session|(spring|fall)\s+20\d\d|20\d\d\s*[-–]\s*(20)?\d\d)\b", re.I)

_CONTENT_TITLES = {"introduction"}                       # first chapter
_SUMMARY_TITLES = {"abstract", "executive summary"}       # processed like a chapter
# Author's own parts: never processed, even between the Abstract and chapter 1
_KEEP_TITLES = {
    "declaration", "certificate", "certification", "approval", "undertaking",
    "acknowledgement", "acknowledgements", "dedication",
}
_LIST_TITLE_RE = re.compile(
    r"^(table\s+of\s+(contents|figures|tables)|contents|list\s+of\s+(figures|tables|abbreviations|"
    r"symbols|acronyms|appendices))\s*:?$", re.I)
_FRONT_TITLES = {
    "abstract", "executive summary", "acknowledgement", "acknowledgements",
    "declaration", "dedication",
}
_LIST_PAGE_RE = re.compile(
    r"^(table\s+of\s+(contents|figures)|contents|list\s+of\s+\w+.*)\s*:?$", re.I)
_NOT_COVER_LINES = _CONTENT_TITLES | _FRONT_TITLES | {"references"}
_INFO_TITLE_RE = re.compile(
    r"^(final\s+year\s+)?(fyp\s+)?project\s+"
    r"(description|information|info|details?|summary|profile|data\s*sheet|registration(\s+form)?)\s*:?$", re.I)
_INFO_LABELS = {
    "project title": r"project\s+title|title\s+of\s+(the\s+)?project",
    "members": r"(group|team)\s+members?|student\s+names?",
    "supervisor": r"supervisor",
    "registration": r"registration|reg\.?\s*no",
    "session": r"session|semester",
    "department": r"department",
    "area": r"project\s+(area|category|domain)|tools\s+(and|&)\s+technolog",
}
_TOC_ENTRY_RE = re.compile(r"(\.{3,}|…|\t)\s*([0-9]+|[ivxl]+)\s*$", re.I)
_CHAPTER_ONE_RE = re.compile(r"^chapter\s*[-:]?\s*(1|one|i)\b", re.I)
_NUMBERED_RE = re.compile(r"^\s*(chapter\s+\w+|\d+(\.\d+)*[.)]?\s+[A-Za-z])", re.I)
# On a cover, "01 May 2026" is a date; only "1. Title" / "1.2 Title" / "Chapter x" is a heading
_COVER_HEADING_RE = re.compile(r"^\s*(chapter\s+\w+|\d+(\.\d+)+\.?\s+[A-Za-z]|\d+[.)]\s+[A-Za-z])", re.I)


def _p_text(p) -> str:
    out = []
    for node in p.iter(qn("w:t"), qn("w:tab")):
        if node.tag == qn("w:t"):
            out.append(node.text or "")
        elif node.getparent().tag == qn("w:r"):  # not a tab-stop definition
            out.append("\t")
    return "".join(out).strip()


def _title_key(text: str) -> str:
    """'1. Introduction' / 'Chapter 1: Introduction' -> 'introduction'."""
    t = re.sub(r"^\s*(chapter\s+(\d+|one|[ivx]+)\b|\d+(\.\d+)*[.)]?)\s*[:.\-–—]?\s*", "", text, flags=re.I)
    return " ".join(t.split()).strip(" :.-–—").lower()


def _lines(elements) -> List[str]:
    return [t for el in elements for p in el.iter(qn("w:p")) for t in [_p_text(p)] if t]


# ── Pages ────────────────────────────────────────────────────────────────────

def _on(el) -> bool:
    return el is not None and el.get(qn("w:val")) not in ("0", "false", "off")


def _page_break_before(el) -> bool:
    if el.tag != qn("w:p"):
        return False
    if _on(el.find(f"{qn('w:pPr')}/{qn('w:pageBreakBefore')}")):
        return True
    # a page break typed in front of the paragraph's own text
    for node in el.iter(qn("w:t"), qn("w:br")):
        if node.tag == qn("w:t"):
            if (node.text or "").strip():
                return False
        elif node.get(qn("w:type")) == "page":
            return bool(_p_text(el))
    return False


def _ends_page(el) -> bool:
    if el.tag == qn("w:p"):
        sect = el.find(f"{qn('w:pPr')}/{qn('w:sectPr')}")
        if sect is not None:
            kind = sect.find(qn("w:type"))
            if kind is None or kind.get(qn("w:val")) != "continuous":
                return True
        if _page_break_before(el):
            return False  # that break is before the text, already handled
    return any(br.get(qn("w:type")) == "page" for br in el.iter(qn("w:br")))


def _style_id(el) -> str:
    style = el.find(f"{qn('w:pPr')}/{qn('w:pStyle')}")
    return (style.get(qn("w:val")) if style is not None else "") or ""


def _break_styles(doc) -> set:
    """Style ids that start a new page (pageBreakBefore, inherited through basedOn)."""
    try:
        styles = {s.get(qn("w:styleId")): s for s in doc.styles.element.findall(qn("w:style"))}
    except Exception:
        return set()
    found = set()
    for style_id, style in styles.items():
        seen = set()
        while style is not None and id(style) not in seen:
            seen.add(id(style))
            flag = style.find(f"{qn('w:pPr')}/{qn('w:pageBreakBefore')}")
            if flag is not None:
                if _on(flag):
                    found.add(style_id)
                break
            base = style.find(qn("w:basedOn"))
            style = styles.get(base.get(qn("w:val"))) if base is not None else None
    return found


def _rendered_break_before(el) -> bool:
    """Word recorded a page turn in front of this paragraph's first text."""
    for node in el.iter(qn("w:t"), qn("w:lastRenderedPageBreak")):
        if node.tag == qn("w:lastRenderedPageBreak"):
            return True
        if (node.text or "").strip():
            return False
    return False


def _opens_section(el) -> bool:
    """A title that always begins a new part, even without any page break."""
    text = _p_text(el)
    if not text or len(text.split()) > 6:
        return False
    key = _title_key(text)
    return bool(
        key in _CONTENT_TITLES or key in _FRONT_TITLES or _CHAPTER_ONE_RE.match(text)
        or _INFO_TITLE_RE.match(text) or _LIST_PAGE_RE.match(text))


def _pages(doc) -> List[List[Any]]:
    """
    Body elements grouped into pages: explicit / section breaks, Word's recorded
    page turns, and section titles. Blank pages dropped.
    """
    break_styles = _break_styles(doc)
    pages: List[List[Any]] = [[]]
    for el in doc.element.body.iterchildren():
        if el.tag == qn("w:sectPr"):
            continue
        starts = _page_break_before(el) or (
            el.tag == qn("w:p")
            and (_style_id(el) in break_styles or _rendered_break_before(el) or _opens_section(el)))
        if starts and pages[-1]:
            pages.append([])
        pages[-1].append(el)
        if _ends_page(el):
            pages.append([])

    def _has_content(page) -> bool:
        return bool(_lines(page)) or any(
            next(el.iter(qn("w:drawing"), qn("w:pict")), None) is not None for el in page)

    return [p for p in pages if _has_content(p)]


# ── Page tests ───────────────────────────────────────────────────────────────

def _looks_like_cover(page) -> bool:
    lines = _lines(page)
    text = "\n".join(lines)
    if not lines or len(text.split()) > _COVER_MAX_WORDS:
        return False
    for line in lines:
        if len(line.split()) > _COVER_MAX_PARA_WORDS:
            return False
        if " ".join(line.lower().split()).strip(" :.") in _NOT_COVER_LINES or _title_key(line) in _CONTENT_TITLES:
            return False
        if _LIST_PAGE_RE.match(line) or (_COVER_HEADING_RE.match(line) and not _REG_RE.search(line)):
            return False
    org, degree, reg = (bool(r.search(text)) for r in (_ORG_RE, _DEGREE_RE, _REG_RE))
    people, session = bool(_PEOPLE_RE.search(text)), bool(_SESSION_RE.search(text))
    return (org or degree or reg) and sum((org, degree, reg, people, session)) >= _COVER_MIN_SIGNALS


def _looks_like_info(page, content_follows: bool) -> bool:
    lines = _lines(page)
    text = "\n".join(lines)
    titled = any(_INFO_TITLE_RE.match(x) for x in lines[:3])
    if not lines or len(text.split()) > (_INFO_TITLED_MAX_WORDS if titled else _INFO_MAX_WORDS):
        return False
    if any(_title_key(x) in (_CONTENT_TITLES | {"abstract", "executive summary"})
           or _CHAPTER_ONE_RE.match(x) for x in lines):
        return False
    if _NUMBERED_RE.match(lines[0]):
        return False
    has_table = any(el.tag == qn("w:tbl") for el in page)
    pairs = sum(1 for x in lines if ":" in x and len(x) < 120)
    if titled:
        # A title alone could be a real chapter: need a form layout or a later Introduction.
        return content_follows or has_table or pairs >= 2
    labels = {k for k, rx in _INFO_LABELS.items() if re.search(rx, text, re.I)}
    return (
        len(labels) >= _INFO_MIN_LABELS
        and bool(labels & {"project title", "members"})
        and (has_table or pairs >= 3)
    )


def list_entry_paragraphs(root) -> set:
    """Paragraphs that are part of a table of contents / list (field result or entry)."""
    inside, depth = set(), 0
    for p in root.iter(qn("w:p")):
        was_open = depth > 0
        for ch in p.iter(qn("w:fldChar")):
            kind = ch.get(qn("w:fldCharType"))
            depth += 1 if kind == "begin" else -1 if kind == "end" else 0
        if (
            was_open
            or _style_id(p).lower().startswith("toc")
            or _TOC_ENTRY_RE.search(_p_text(p))
            or any((h.get(qn("w:anchor")) or "").startswith("_Toc") for h in p.iter(qn("w:hyperlink")))
            or any("PAGEREF" in (i.text or "") for i in p.iter(qn("w:instrText")))
        ):
            inside.add(p)
    return inside


def _find_headings(pages):
    """
    -> (content_start element, first chapter element), either may be None. The
    chapter only bounds where the author's own parts are looked for.
    A styled heading wins over the same words typed in a contents page.
    """
    if not pages or not pages[0]:
        return None, None
    root = pages[0][0].getroottree().getroot()
    entries = list_entry_paragraphs(root)
    styled, plain, numbered_h1, order = {}, {}, None, []
    for page in pages:
        lines = _lines(page)
        on_list_page = bool(lines and _LIST_PAGE_RE.match(lines[0]))
        for el in page:
            order.append(el)
            if el.tag != qn("w:p") or el in entries:
                continue
            text = _p_text(el)
            if not text or len(text.split()) > 10:
                continue
            style = _style_id(el).lower().replace(" ", "")
            key = _title_key(text)
            kind = ("chapter" if key in _CONTENT_TITLES or _CHAPTER_ONE_RE.match(text)
                    else "summary" if key in _SUMMARY_TITLES else None)
            if kind:
                if style.startswith("heading"):
                    styled.setdefault(kind, el)
                elif not on_list_page:
                    plain.setdefault(kind, el)
            numbered = bool(_NUMBERED_RE.match(text)) or el.find(f"{qn('w:pPr')}/{qn('w:numPr')}") is not None
            if numbered_h1 is None and style == "heading1" and numbered:
                numbered_h1 = el

    def pick(kind):
        return styled[kind] if kind in styled else plain.get(kind)

    chapter, summary = pick("chapter"), pick("summary")
    if chapter is None:
        chapter = numbered_h1
    start = chapter
    if summary is not None and (chapter is None or order.index(summary) < order.index(chapter)):
        start = summary
    return start, chapter


# ── The author's own parts after content_start ────────────────────────────

def _is_heading_style(el) -> bool:
    return _style_id(el).lower().startswith("heading")


def _section_kind(el, before_anchor: bool, entries) -> Optional[str]:
    """"list" / "front" when `el` opens one of the author's own parts."""
    if el.tag != qn("w:p"):
        galleries = (g.get(qn("w:val")) or "" for g in el.iter(qn("w:docPartGallery")))
        return "list" if any("contents" in g.lower() for g in galleries) else None
    text = " ".join(_p_text(el).split())
    if any(re.search(r"(^|\s)TOC\s", (i.text or "") + " ") for i in el.iter(qn("w:instrText"))):
        return "list"
    if not text or len(text.split()) > 6 or el in entries:
        return None
    if _LIST_TITLE_RE.match(text):
        return "list"
    if before_anchor and _title_key(text) in _KEEP_TITLES:
        return "front"
    return None


def _keep_sections(doc, start_el, anchor_el) -> List[tuple]:
    """(first, last) elements of the author's own parts after content_start."""
    children = [el for el in doc.element.body.iterchildren() if el.tag != qn("w:sectPr")]
    entries = list_entry_paragraphs(doc.element.body)
    break_styles = _break_styles(doc)
    begin = children.index(start_el)
    anchor = children.index(anchor_el)
    sections, i = [], begin + 1
    while i < len(children):
        el = children[i]
        kind = None if el is anchor_el else _section_kind(el, i < anchor, entries)
        if kind and i > anchor and el.tag == qn("w:p"):
            # in the chapters, only a real list (title followed by entries) is protected
            following = next((c for c in children[i + 1:] if _lines([c])), None)
            if not (el in entries or (following is not None and following in entries)):
                kind = None
        if not kind:
            i += 1
            continue
        j = i + 1
        while j < len(children) and el.tag == qn("w:p"):
            nxt, prev = children[j], children[j - 1]
            if nxt is anchor_el:
                break
            text = _p_text(nxt) if nxt.tag == qn("w:p") else ""
            if text and nxt not in entries:
                if (_is_heading_style(nxt) or _title_key(text) in (_CONTENT_TITLES | _SUMMARY_TITLES)
                        or _section_kind(nxt, j < anchor, entries)):
                    break
                # a list also ends where its page ends
                if kind == "list" and (_ends_page(prev) or _page_break_before(nxt)
                                       or _style_id(nxt) in break_styles or _rendered_break_before(nxt)):
                    break
            j += 1
        sections.append((el, children[j - 1]))
        i = j
    return sections


# ── Detection ────────────────────────────────────────────────────────────────

def _paragraph_index(doc, element) -> int:
    """pN index (position in doc.paragraphs) of the first paragraph at/after `element`."""
    count = 0
    for child in doc.element.body.iterchildren():
        if child is element:
            break
        if child.tag == qn("w:p"):
            count += 1
    return count


def _detect(doc):
    """-> (OwnPages, content_start element, first chapter element)."""
    pages = _pages(doc)
    # The cover is the first page with content and must be followed by a page/section break.
    if len(pages) < 2 or not _looks_like_cover(pages[0]):
        return OwnPages(), None, None

    rest = pages[1:]
    own_info = len(rest) >= 2 and _looks_like_info(rest[0], _find_headings(rest[1:])[0] is not None)
    if own_info:
        rest = rest[1:]

    start_el, chapter_el = _find_headings(rest)
    target = start_el
    if target is None:
        target = next((el for page in rest for el in page if el.tag == qn("w:p") and _p_text(el)), None)
    if target is None:
        return OwnPages(), None, None

    start = _paragraph_index(doc, target)
    own = OwnPages(True, own_info, start if start_el is not None else 0, start)
    return own, target, chapter_el if chapter_el is not None else target


def detect_own_pages(source) -> OwnPages:
    """`source` is a .docx path or a python-docx Document. Never raises."""
    try:
        doc = Document(source) if isinstance(source, str) else source
        return _detect(doc)[0]
    except Exception as exc:
        print(f"[frontmatter] WARNING: own-page detection failed, using old behaviour: {exc!r}")
        return OwnPages()


# ── Marker stored in the working copy ────────────────────────────────────────

def _bookmark_names(doc) -> set:
    return {bm.get(qn("w:name")) for bm in doc.element.body.iter(qn("w:bookmarkStart"))}


def own_list_kinds(doc) -> set:
    """
    {"toc", "lof", "lot"} the AUTHOR already has (heading text or field code),
    not counting the lists we generated ourselves.
    """
    from docx_tools.docx_fields import _generated_list_elements

    children = list(doc.element.body)
    ours = set(_generated_list_elements(doc))

    kinds = set()
    for child in children:
        if child in ours:
            continue
        for gallery in child.iter(qn("w:docPartGallery")):
            if "contents" in (gallery.get(qn("w:val")) or "").lower():
                kinds.add("toc")
        for p in child.iter(qn("w:p")):
            text = " ".join(_p_text(p).split())
            title = re.sub(r"^\s*\d+(\.\d+)*[.)]?\s*", "", text).strip(" :").lower()
            if title in ("table of contents", "contents"):
                kinds.add("toc")
            elif title in ("list of figures", "table of figures"):
                kinds.add("lof")
            elif title in ("list of tables", "table of tables"):
                kinds.add("lot")
            codes = ["".join(i.text or "" for i in p.iter(qn("w:instrText")))]
            codes += [f.get(qn("w:instr"), "") for f in p.iter(qn("w:fldSimple"))]
            for code in codes:
                if not re.search(r"(^|\s)TOC\s", code + " "):
                    continue
                caption = re.search(r'\\c\s+"?(\w+)', code)
                if caption is None:
                    kinds.add("toc")
                elif caption.group(1).lower().startswith("fig"):
                    kinds.add("lof")
                elif caption.group(1).lower().startswith("tab"):
                    kinds.add("lot")
    return kinds


def content_type(text: str) -> str:
    """What kind of heading content_start is, for the log line."""
    key = _title_key(text)
    if key in _SUMMARY_TITLES or key in _CONTENT_TITLES:
        return key
    if _CHAPTER_ONE_RE.match(text):
        return "chapter 1"
    return "numbered heading 1" if _NUMBERED_RE.match(text) else "heading 1"


def skipped_paragraph_indices(doc) -> set:
    """
    pN indices no check or fix may touch: the author's front matter and the lists
    we generated. Empty for a document without its own cover.
    """
    if OWN_COVER_BOOKMARK not in _bookmark_names(doc):
        return set()
    from docx_tools.docx_fields import skipped_elements

    skipped = skipped_elements(doc)
    return {i for i, p in enumerate(doc.paragraphs) if p._element in skipped}


def read_marker(doc) -> OwnPages:
    from docx_tools.docx_fields import find_formatify_body_start_element

    names = _bookmark_names(doc)
    if OWN_COVER_BOOKMARK not in names:
        return OwnPages()
    target = find_formatify_body_start_element(doc)
    if target is None:
        return OwnPages()
    text = _p_text(target)
    found = bool(
        _title_key(text) in (_CONTENT_TITLES | _SUMMARY_TITLES)
        or _CHAPTER_ONE_RE.match(text) or _NUMBERED_RE.match(text))
    start = _paragraph_index(doc, target)
    return OwnPages(True, OWN_INFO_BOOKMARK in names, start if found else 0, start)


def _add_bookmark(element, name: str, bookmark_id: int) -> None:
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(bookmark_id))
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(bookmark_id))
    if element.tag != qn("w:p"):  # table / content control: use its first paragraph
        element = next(element.iter(qn("w:p")))
    p_pr = element.find(qn("w:pPr"))
    element.insert(0 if p_pr is None else 1, start)
    element.append(end)


def move_marker(old_element, new_element) -> None:
    """Move the content_start bookmarks from `old_element` to a heading inserted before it."""
    from docx_tools.docx_fields import FORMATIFY_BODY_START_BOOKMARK

    ours = (FORMATIFY_BODY_START_BOOKMARK, OWN_COVER_BOOKMARK, OWN_INFO_BOOKMARK)
    root = old_element.getroottree().getroot()
    if not any(b.get(qn("w:name")) == OWN_COVER_BOOKMARK for b in root.iter(qn("w:bookmarkStart"))):
        return
    for start in old_element.findall(qn("w:bookmarkStart")):
        if start.get(qn("w:name")) not in ours:
            continue
        bookmark_id = start.get(qn("w:id"))
        for end in old_element.findall(qn("w:bookmarkEnd")):
            if end.get(qn("w:id")) == bookmark_id:
                old_element.remove(end)
        old_element.remove(start)
        _add_bookmark(new_element, start.get(qn("w:name")), int(bookmark_id))


def mark_own_pages(doc) -> OwnPages:
    """Detect and bookmark an uploaded Document (in memory). Never raises."""
    try:
        from docx_tools.docx_fields import FORMATIFY_BODY_START_BOOKMARK

        names = _bookmark_names(doc)
        if FORMATIFY_BODY_START_BOOKMARK in names:  # already marked, or Formatify made the pages
            return read_marker(doc)
        own, target, chapter = _detect(doc)
        if target is None:
            return own
        sections = _keep_sections(doc, target, chapter)
        ids = [int(b.get(qn("w:id")) or 0) for b in doc.element.body.iter(qn("w:bookmarkStart"))]
        next_id = max(ids, default=0) + 1
        wanted = [(target, FORMATIFY_BODY_START_BOOKMARK), (target, OWN_COVER_BOOKMARK)]
        if own.own_info:
            wanted.append((target, OWN_INFO_BOOKMARK))
        for number, (first, last) in enumerate(sections, start=1):
            if next(first.iter(qn("w:p")), None) is None or next(last.iter(qn("w:p")), None) is None:
                continue
            wanted += [(first, f"{KEEP_START}{number}"), (last, f"{KEEP_END}{number}")]
        for offset, (element, name) in enumerate(wanted):
            _add_bookmark(element, name, next_id + offset)
        return own
    except Exception as exc:
        print(f"[frontmatter] WARNING: own-page marking failed, using old behaviour: {exc!r}")
        return OwnPages()


def resolve_own_pages(docx_path: str) -> OwnPages:
    """Marker if present; detection for a never-processed DOCX; otherwise nothing. Never raises."""
    try:
        if not docx_path or not str(docx_path).lower().endswith(".docx"):
            return OwnPages()
        from docx_tools.docx_fields import FORMATIFY_BODY_START_BOOKMARK

        doc = Document(docx_path)
        if FORMATIFY_BODY_START_BOOKMARK in _bookmark_names(doc):
            return read_marker(doc)
        return _detect(doc)[0]
    except Exception as exc:
        print(f"[frontmatter] WARNING: own-page lookup failed, using old behaviour: {exc!r}")
        return OwnPages()


# ── Analysis ─────────────────────────────────────────────────────────────────

def _pid_index(paragraph_id: str) -> Optional[int]:
    m = re.match(r"p(\d+)$", paragraph_id or "")
    return int(m.group(1)) if m else None


def body_for_analysis(doc_model: Any, docx_path: str, doc_id: Any = None) -> Any:
    """
    DocumentModel the checks should read. With own pages: from content_start on,
    without the author's own parts and generated lists; paragraph ids and PAGE
    NUMBERS unchanged. Otherwise the existing front-matter skip, exactly as before.
    Logs one line when doc_id is given.
    """
    own = resolve_own_pages(docx_path)
    if own.own_cover:
        try:
            doc = Document(docx_path)
            if OWN_COVER_BOOKMARK not in _bookmark_names(doc):
                mark_own_pages(doc)  # a copy that was never processed
            skipped = skipped_paragraph_indices(doc)

            def kept(pid: str) -> bool:
                index = _pid_index(pid) or 0
                return index >= own.start_index and index not in skipped

            paras = [p for p in doc_model.paragraphs if kept(p.paragraph_id)]
            if paras:
                first_page = paras[0].page_number
                images = [
                    img for img in doc_model.images
                    if (kept(img.paragraph_id) if _pid_index(img.paragraph_id) is not None
                        else img.page_number >= first_page)
                ]
                if doc_id is not None:
                    if own.content_start:
                        kind = content_type(doc.paragraphs[own.content_start].text.strip())
                        where = f"block {own.content_start} (page {first_page}) type={kind}"
                    else:
                        where = f"not found, processing from block {own.start_index} (page {first_page}) type=none"
                    print(f"[frontmatter] doc={doc_id} own_cover=True own_info={own.own_info} "
                          f"content_start={where} -> existing pages kept")
                return doc_model.model_copy(update={"paragraphs": paras, "images": images})
        except Exception as exc:
            print(f"[frontmatter] WARNING: could not trim own pages, using old behaviour: {exc!r}")
    elif doc_id is not None:
        print(f"[frontmatter] doc={doc_id} own_cover=False own_info=False")

    from docx_tools.review_blocks import strip_frontmatter_from_document
    return strip_frontmatter_from_document(doc_model)
