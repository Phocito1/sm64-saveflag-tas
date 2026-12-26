import json,collections
R=[json.loads(l) for l in open('runs/tol/sweep_vcutm.21.jsonl')]
R=[r for r in R if 'a' in r]
Z=((0,0x5c000,'vec/zbuf/gap'),(0x5c000,0x1c1000,'pool'),(0x1c1000,0x207700,'audio heap,stacks'),(0x207700,0x246000,'save,gfx'),(0x246000,0x32b000,'code'),(0x32b000,0x390000,'data'))
for lo,hi,n in Z:
    v=[r for r in R if lo<=r['a']<hi]
    print(n,len(v),'dead',sum(r['dead'] for r in v),'tags',[(hex(r['a']),r['n'],r['tags'],r['path'],r['dead']) for r in v if r['tags'] or r['path']!=[[18,1],[16,1]] and not r['dead']])
