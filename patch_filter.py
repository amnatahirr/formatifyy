s = open('filter_pairs.py', encoding='utf-8').read()
edits = [
 ("\n        elif junk_c(r['chapter']): bad.add(r['para_id']); why['junk_chapter'] += 1", ""),
 ("if junk_h(r['heading']) or junk_c(r['chapter']): nd['neg_junk_target'] += 1; continue",
  "if junk_h(r['heading']): nd['neg_junk_target'] += 1; continue"),
 ("    rows = load(raw)\n",
  "    rows = load(raw)\n    for r in rows:\n        if junk_c(r['chapter']): r['chapter'] = ''\n"),
 ("rr = load(rraw); rout = [r for r in rr if r['para_id'] not in bad]",
  "rr = load(rraw)\n        for r in rr:\n            if junk_c(r['chapter']): r['chapter'] = ''\n        rout = [r for r in rr if r['para_id'] not in bad]"),
]
for a, b in edits:
    assert s.count(a) == 1, 'no match: ' + a[:50]
    s = s.replace(a, b)
open('filter_pairs.py', 'w', encoding='utf-8').write(s)
print('patched')
