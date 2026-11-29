import json, glob, statistics
tot = sus = 0; ex = []
for f in glob.glob('brain/ml/data/parsed/*.jsonl'):
    rows = [json.loads(l) for l in open(f, encoding='utf-8')]
    big = [r for r in rows if len(r['text'].split()) > 30 and isinstance(r.get('font_size'), (int, float))]
    if not big: continue
    med = statistics.median(r['font_size'] for r in big)
    for r in big:
        tot += 1
        if r['bold'] or r['font_size'] >= med + 1.5:
            sus += 1
            if len(ex) < 8: ex.append((r['page'], r['font_size'], r['bold'], r['text'][:60]))
print('long blocks:', tot, ' with heading-like style:', sus)
for e in ex: print(e)
