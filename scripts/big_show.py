import json,glob
for f in sorted(glob.glob('runs/rsp_pictures/*.jsonl')):
    for l in open(f):
        r=json.loads(l)
        print(f.split('\\')[-1], r['src'], r['line'], 'ALIVE' if r['alive'] else 'dead', r['first'], r['vi'], 'far', r['far'][:2])
        for d in r['odd'][:7]:
            print('    ', d['task'], hex(d['end'] or 0), 'long', d['long'], 'line', d.get('line'), d.get('x'), d.get('cmd'), d.get('handler'), d.get('buf'), 'W', [[hex(x) if isinstance(x,int) and not isinstance(x,bool) else x for x in w] for w in d['writes'][:3]], len(d['writes']), 'imem', str(d['imem'])[:80])
