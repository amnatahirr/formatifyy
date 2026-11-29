import json
rows = [json.loads(l) for l in open('brain/ml/data/para_rel/pairs_train.jsonl', encoding='utf-8')]
pos = [r for r in rows if r['label'] == 1]
same = [r for r in pos if r['heading'].strip().lower() == r['chapter'].strip().lower()]
print('positives:', len(pos), ' heading == chapter:', len(same), round(100*len(same)/len(pos), 1), '%')
hn = [r for r in rows if r['neg_type'] == 'hard']
print('hard negatives:', len(hn))
