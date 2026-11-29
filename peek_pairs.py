import json, random, glob
c = [p for p in glob.glob('brain/ml/**/pairs_train.jsonl', recursive=True) if 'para_rel' in p.replace('\\','/')]
print('found:', c)
p = c[0]
rows = [json.loads(l) for l in open(p, encoding='utf-8')]
print(p, len(rows), 'rows; keys:', list(rows[0].keys()))
random.seed(1)
for r in random.sample(rows, 20):
    print({k: (v[:260] if isinstance(v, str) else v) for k, v in r.items()})
    print()
