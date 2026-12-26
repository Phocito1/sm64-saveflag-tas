import json,collections
R=[json.loads(l) for l in open('runs/tol/natural.jsonl')]
print(len(R),'alive',sum(r['alive'] for r in R),'derailed',sum(r['first'] is not None for r in R))
def zone(a):
    for lo,hi,n in ((0,0x400,'vectors'),(0x400,0x25C00,'zbuf'),(0x25C00,0x5C000,'gap'),(0x5C000,0x1C1000,'pool'),(0x1C1000,0x1D0C00,'heap?'),(0x1D0C00,0x201000,'audio heap'),(0x201000,0x207700,'stacks'),(0x207700,0x207900,'SAVE'),(0x207900,0x246000,'gfx'),(0x246000,0x32B000,'code'),(0x32b000,0x38F800,'data'),(0x38f800,0x400000,'fb')):
        if lo<=a<hi:return n
    return 'oob'
Z=collections.Counter(); ex=collections.defaultdict(collections.Counter)
for r in R:
    ts=[]
    for vi,task,a,sp,n,c,sk,pc,bad,new,d in r['recs']:
        if task not in ts and bad: ts.append(task)
        k=min(ts.index(task),4) if bad else 'n'
        if new:
            z=zone(a); Z[k,z,'alive' if r['alive'] else 'dead']+=1
            ex[k,z][hex(a),hex(n),c]+=1
for k,v in sorted(Z.items(),key=str): print(k,v)
for k,v in sorted(ex.items(),key=str):
    if k[1] not in('oob','fb','vectors','zbuf'): print(k,len(v),v.most_common(14))
