import glob, os, json, csv
c = [p for p in glob.glob('brain/ml/**/*', recursive=True)
     if os.path.isfile(p) and 'para_rel' in p.replace('\\','/') and 'raw' not in p
     and p.lower().endswith(('.jsonl','.csv','.json'))]
for p in sorted(c):
    try:
        with open(p, encoding='utf-8') as f:
            first = f.readline()
        if p.endswith('.csv'): cols = next(csv.reader([first]))
        elif p.endswith('.jsonl'): cols = list(json.loads(first).keys())
        else: cols = first[:80]
    except Exception as e:
        cols = f'(unreadable: {e})'
    print(p, os.path.getsize(p)//1024, 'KB', cols)
