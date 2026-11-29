import json, random
rows = [json.loads(l) for l in open('brain/ml/data/para_rel/pairs_train.jsonl', encoding='utf-8')]
pos = [r for r in rows if r['label'] == 1]
same = [r for r in pos if r['heading'].strip().lower() == r['chapter'].strip().lower()]
longh = [r for r in pos if len(r['heading'].split()) >= 7]
print('positives with 7+ word heading (likely a step, not a heading):', len(longh), round(100*len(longh)/len(pos), 1), '%')
random.seed(2)
for r in random.sample(same, 15):
    print(r['report'][:25], '|', r['heading'][:40], '|', r['paragraph'][:200])
    print()
