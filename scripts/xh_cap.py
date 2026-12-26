import json,glob,collections,struct
c=collections.Counter(); P=collections.defaultdict(set)
for g in glob.glob("runs/xh/fplaces.*.jsonl"):
    s=g.split(".")[-2]
    import os
    if os.path.exists(f"runs/xh/log/near_{g.split('.')[-3][-1]}_{s}.log"): continue
    for l in open(g):
        if l.endswith("\n"):
            j=json.loads(l); c[j["head"],j["pic"]]+=1; P[j["head"],j["pic"]].add(tuple(round(v,1) for v in struct.unpack(">3f",bytes.fromhex(j["P"]))))
n=sum(c.values()); f=collections.Counter(c.values()); print("finds",n,"distinct",len(c),"times found",dict(f),"Chao1 total estimate",len(c)+f[1]**2/(2*max(1,f[2])))
for k,v in list(P.items())[:40]: print(k,c[k],sorted(v)[:3])
