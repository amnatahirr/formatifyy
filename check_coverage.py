import json, collections
D = 'brain/ml/data/para_rel'
def reps(p):
    c = collections.Counter()
    for l in open(p, encoding='utf-8'):
        r = json.loads(l)
        if r['label'] == 1: c[r['report']] += 1
    return c
for s in ['train', 'val', 'test']:
    a = reps(f'{D}/pairs_raw/pairs_{s}.jsonl'); b = reps(f'{D}/pairs_{s}.jsonl')
    gone = [k[:30] for k in a if k not in b]
    low = [(k, a[k], b[k]) for k in a if k in b and b[k] < 0.4 * a[k]]
    print(s, 'reports', len(a), '->', len(b), '| gone:', gone, '| kept <40%:', len(low))
    for k, x, y in sorted(low, key=lambda t: t[2] - t[1])[:5]:
        print('    ', k[:35], x, '->', y)
