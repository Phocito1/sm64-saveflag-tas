import json,collections,sys,glob
sys.path.insert(0,'scripts')
f=sys.argv[1] if len(sys.argv)>1 else 'runs/tol/fine_vcutm.jsonl'
by=collections.defaultdict(list)
for l in open(f):
    r=json.loads(l)
    if 'a' in r: by[r['n'],r['a']].append(r)
for (n,a),v in sorted(by.items()):
    c=collections.Counter(t for r in v if not r['dead'] for t in r['tags']); d=sum(r['dead'] for r in v)
    if c: print(f"{a:06x} +{n:02x} n{len(v)} dead {d}",dict(c),'paths',collections.Counter(str(r['path'][-1]) for r in v if not r['dead']).most_common(3))
print('starts tested',len(by),'last',hex(max(a for n,a in by)))
