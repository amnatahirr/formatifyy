"""Paragraph/section extraction from parsed-report JSONL + filters (self-contained)."""
import json, re, statistics
import pconfig as C

CAP_RE = re.compile(r"^\s*(figure|fig\.?)\s*(\d+(?:[.\-]\d+)*)\s*[:.\-–—]?\s*(.*)$", re.I)
NUM_HEAD_RE = re.compile(r"^\s*(\d+(?:\.\d+){0,3})[.)]?\s+(\S.*)$")
CHAPTER_RE = re.compile(r"^\s*chapter\s+(\d+|[ivx]+)\b[\s:.\-–—]*(.*)$", re.I)
STYLE_HEAD_RE = re.compile(r"heading\s*([1-4])", re.I)
BULLET_RE = re.compile(r"^\s*([•●▪■◦o\-–*]|\d+[.)])\s")
LIST_RE = re.compile(r"\b1\.\s.+\b2\.\s")
SKIP_HEADINGS = {"list of figures", "list of tables", "table of contents", "contents", "references", "bibliography",
                 "abstract", "acknowledgement", "acknowledgements", "declaration", "list of abbreviations",
                 "appendix", "figures", "tables", "dedication", "certificate", "plagiarism undertaking"}
OVERVIEW = {"introduction", "conclusion", "conclusions", "summary", "overview", "future work", "background",
            "conclusion and future work", "executive summary", "chapter summary"}   # mention everything -> never flagged
STARTERS = set("""the this these those our we it in a an as for there each all some most many currently moreover however
also after before when while if to with since because during both one any every they he she you i my their his her its such
here at on by from using based according although though once within without between another first second third finally
initially overall today nowadays generally basically usually normally recently""".split())
JOIN = {"and", "of", "for", "in", "to", "&", "/", "vs", "the", "or", "on"}


def read_jsonl(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try: out.append(json.loads(line))
                except json.JSONDecodeError: pass
    return out


def norm(s): return re.sub(r"[^a-z0-9 ]+", " ", (s or "").lower()).strip()
def tokens(s): return {t for t in norm(s).split() if len(t) > 2}
def jaccard(a, b):
    a, b = tokens(a), tokens(b)
    return len(a & b) / len(a | b) if a and b else 0.0


def strip_num(t):
    return re.sub(r"^\s*(chapter\s+(\d+|[ivx]+)\b[\s:.\-–—]*|\d+(\.\d+)*[.)]?\s*)", "", t or "", flags=re.I).strip(" :.-–—")


def clean_heading(t): return " ".join(strip_num(t).split())


def make_query(heading, chapter=""):
    h, c = clean_heading(heading), clean_heading(chapter)
    return f"{c} | {h}" if c and norm(c) != norm(h) else h


def is_overview(heading):
    n = norm(strip_num(heading))
    return (not n) or n in OVERVIEW or n in SKIP_HEADINGS or any(n.endswith(" " + k) or n == k for k in OVERVIEW)


def median_font(blocks):
    s = [b.get("font_size") for b in blocks if isinstance(b.get("font_size"), (int, float)) and len((b.get("text") or "").split()) > 15]
    return statistics.median(s) if s else None


def heading_level(b, med):
    t = (b.get("text") or "").strip(); words = t.split()
    if not t or len(words) > 14 or len(t) > 120 or CAP_RE.match(t) or t.lower().startswith("table "):
        return None
    sm = STYLE_HEAD_RE.search(str(b.get("style", "")))
    if sm: return int(sm.group(1))
    fs = b.get("font_size")
    emph = bool(b.get("bold")) or (isinstance(fs, (int, float)) and med and fs >= med + 0.5)
    if CHAPTER_RE.match(t) and emph: return 1
    nm = NUM_HEAD_RE.match(t)
    if nm and emph and not t.endswith((".", ":", ",")) and len(words) <= 12:
        rest = nm.group(2)
        if rest[:1].isupper() and sum(c.isalpha() for c in rest) >= 3:
            return min(len(nm.group(1).split(".")), 4)
    return None


def glued_heading(t):
    """'Project Scope Our software ...' : heading words stuck in front of a sentence."""
    w = t.split(); i = last = -1
    i = 0
    while i < len(w):
        if w[i][:1].isupper(): last = i
        elif w[i].lower() in JOIN: pass
        else: break
        i += 1
    end = last + 1
    return (end >= 2 and end - 1 <= 5 and end < len(w) and w[end - 1].strip(",.").lower() in STARTERS
            and w[end][:1].islower())


def paragraph_ok(text):
    t = " ".join((text or "").split()); n = len(t.split())
    if n < C.MIN_WORDS: return False, "short"
    if n > C.MAX_WORDS_KEEP: return False, "too_long"
    if CAP_RE.match(t) or re.match(r"^(table|figure|fig\.)\b", t, re.I): return False, "caption"
    if re.search(r"\.{5,}|…{2,}", t): return False, "dot_leaders"
    if BULLET_RE.match(t): return False, "bullet_or_numbered"
    if not t[0].isupper(): return False, "lowercase_start"
    if LIST_RE.search(t[:300]): return False, "numbered_list"
    if sum(c.isalpha() for c in t) / max(1, len(t.replace(" ", ""))) < 0.75: return False, "not_prose"
    if glued_heading(t): return False, "glued_heading"
    return True, ""


def parse_report(blocks):
    """-> sections (non-skipped, non-overview eligible ones flagged 'ok'), paragraphs, drop-reason counts."""
    med = median_font(blocks)
    secs, paras, drops = [], [], {}
    cur, chapter = None, ""
    def drop(r): drops[r] = drops.get(r, 0) + 1
    for pos, b in enumerate(blocks):
        t = " ".join((b.get("text") or "").split())
        if not t: continue
        lvl = heading_level(b, med)
        if lvl:
            if lvl == 1:
                chapter = (CHAPTER_RE.match(t).group(2) or t) if CHAPTER_RE.match(t) else t
            alpha = sum(c.isalpha() for c in t) >= 3
            cur = {"sec_id": len(secs), "heading": t, "chapter": chapter, "level": lvl, "ok": alpha and not is_overview(t)}
            secs.append(cur)
            continue
        ok, why = paragraph_ok(t)
        if not ok:
            if why != "short": drop(why)
            continue
        if cur is None: drop("before_first_heading"); continue
        if not cur["ok"]: drop("overview_or_front_matter"); continue
        paras.append({"text": t, "sec_id": cur["sec_id"], "pos": pos})
    return secs, paras, drops
