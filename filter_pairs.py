import json, re, os, shutil, collections
D = 'brain/ml/data/para_rel'
MON = r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*'
JUNK_H = [re.compile(r'^\s*(\d{1,2}\s+)?' + MON + r'\.?\s+\d{4}\s*$', re.I),
          re.compile(r'^\s*(figure|fig\.|table)\s*\d', re.I),
          re.compile(r'list of (tables|figures)|table of contents|turnitin|originality|plagiarism', re.I)]
def junk_h(h):
    h = h.strip()
    return len(h.split()) >= 7 or any(p.search(h) for p in JUNK_H)
def junk_c(c):
    c = c.strip()
    return c == '' or c.lower() == 'chapter' or len(re.findall(r'\d\.\s', c)) >= 2 or junk_h(c)
STOP = set('system systems chapter project application software based user users using used with that from what this will your have been into over also their they them than then when which where while about design analysis description general overview introduction diagram'.split())
def stems(t): return {w[:5] for w in re.findall(r'[a-z]{4,}', t.lower()) if w not in STOP}
CATS = {'testing': r'\btest', 'requirements': r'requirement|non-?functional',
        'literature': r'literature|related work|existing system|background',
        'conclusion': r'conclusion|future work|lessons'}
def cats(s): return {k for k, p in CATS.items() if re.search(p, s.lower())}

def load(p): return [json.loads(l) for l in open(p, encoding='utf-8')]
def save(p, rows):
    with open(p, 'w', encoding='utf-8') as fh:
        for r in rows: fh.write(json.dumps(r, ensure_ascii=False) + '\n')

os.makedirs(D + '/pairs_raw', exist_ok=True)
for split in ['train', 'val', 'test']:
    f = f'{D}/pairs_{split}.jsonl'; raw = f'{D}/pairs_raw/pairs_{split}.jsonl'
    if not os.path.exists(raw): shutil.copy(f, raw)
    rows = load(raw)
    for r in rows:
        if junk_c(r['chapter']): r['chapter'] = ''
    pos_map = {r['para_id']: r['heading'] + ' | ' + r['chapter'] for r in rows if r['label'] == 1}
    bad, why = set(), collections.Counter()
    for r in rows:
        if r['label'] != 1: continue
        if junk_h(r['heading']): bad.add(r['para_id']); why['junk_heading'] += 1
    grp = collections.defaultdict(list)
    for r in rows:
        if r['label'] == 1 and r['para_id'] not in bad and r['heading'].strip().lower() == r['chapter'].strip().lower():
            grp[(r['report'], r['sec_id'])].append(r)
    for g in grp.values():
        g.sort(key=lambda r: int(r['para_id'].split('-p')[1]))
        for r in g[2:]: bad.add(r['para_id']); why['chapter_level_beyond_2'] += 1
    out, nd = [], collections.Counter()
    for r in rows:
        if r['para_id'] in bad: continue
        if r['label'] == 0:
            if junk_h(r['heading']): nd['neg_junk_target'] += 1; continue
            if cats(r['heading']) & cats(pos_map.get(r['para_id'], '')): nd['neg_same_category'] += 1; continue
            if stems(r['heading']) & stems(r['paragraph']): nd['neg_heading_words_in_paragraph'] += 1; continue
        out.append(r)
    save(f, out)
    p = sum(r['label'] for r in out)
    has_neg = {r['para_id'] for r in out if r['label'] == 0}
    no_neg = sum(1 for r in out if r['label'] == 1 and r['para_id'] not in has_neg)
    print(split, 'paragraphs dropped:', len(bad), dict(why), '| neg rows dropped:', dict(nd))
    print('   rows', len(rows), '->', len(out), '| pos', p, 'neg', len(out) - p, '| positives left with 0 negatives:', no_neg)
    rk, rraw = f'{D}/rank_{split}.jsonl', f'{D}/pairs_raw/rank_{split}.jsonl'
    if split != 'train' and os.path.exists(rk):
        if not os.path.exists(rraw): shutil.copy(rk, rraw)
        rr = load(rraw)
        for r in rr:
            if junk_c(r['chapter']): r['chapter'] = ''
        rout = [r for r in rr if r['para_id'] not in bad]
        save(rk, rout); print('   rank', len(rr), '->', len(rout))
