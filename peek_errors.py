import json, csv
D = 'brain/ml/data/para_rel'
pairs = {}
for l in open(f'{D}/pairs_val.jsonl', encoding='utf-8'):
    r = json.loads(l); pairs[r['pair_id']] = r
rows = []
for s in csv.DictReader(open(f'{D}/scores/bi_minilm.csv', encoding='utf-8')):
    if s['kind'] == 'pv' and s['mode'] == 'chap' and s['pair_id'] in pairs:
        r = dict(pairs[s['pair_id']]); r['score'] = float(s['score']); rows.append(r)
print('joined rows:', len(rows))
def show(r):
    print(f"{r['score']:.3f} | {r['neg_type']} | {r['report'][:18]} | H: {r['heading'][:40]} | C: {r['chapter'][:30]}")
    print('    ', r['paragraph'][:200]); print()
neg = sorted([r for r in rows if r['label'] == 0], key=lambda r: -r['score'])[:15]
pos = sorted([r for r in rows if r['label'] == 1], key=lambda r: r['score'])[:15]
print('=== 15 HIGHEST-SCORING NEGATIVES ==='); [show(r) for r in neg]
print('=== 15 LOWEST-SCORING POSITIVES ==='); [show(r) for r in pos]
