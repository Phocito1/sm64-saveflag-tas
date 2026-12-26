import json,glob,collections
def show(name,pat,fi,si):
    F=collections.defaultdict(set)
    for g in glob.glob(pat):
        for l in open(g):
            if l.endswith("\n"):
                j=json.loads(l)
                for h in j.get("hits",[]):
                    if isinstance(h,list): F[h[fi]].add((j["pic"],h[si],h[0]))
    good={f:v for f,v in F.items() if int(f,16)&0x200 and min(s for _,s,_ in v)<50}
    dr=[f for f in F if int(f,16)&0x200]
    print(name,"flag words",len(F),"pictures",len({p for v in F.values() for p,_,_ in v}),"drained words",len(dr),"good words",{f:[(p,s,e) for p,s,e in v][:3] for f,v in good.items()})
    return F
show("S-06","runs/sh/fplaces.*.jsonl",2,3)
F=show("S-08","runs/xh/fplaces.*.jsonl",1,2)
show("S-08 wrong walk","runs/xh/bad_walk/fplaces.*.jsonl",1,2)
print(sorted([(f,min(s for _,s,_ in v),len({p for p,_,_ in v})) for f,v in F.items()],key=lambda q:q[1]))
