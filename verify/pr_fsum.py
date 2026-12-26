import json,glob,collections
C=collections.defaultdict(collections.Counter)
for g in sorted(glob.glob("runs/pr_review/F2.*.jsonl"))+["runs/pr_review/force.jsonl"]:
    c=collections.defaultdict(collections.Counter)
    for l in open(g):
        j=json.loads(l); w=j["w"]; r=("select" if j["select"] else "no select")+(" alive" if j["alive"] else " stops")
        if isinstance(w,list):
            d=bytes.fromhex(j["d"]); at=lambda a:d[a-w[0]] if w[0]<=a<w[0]+len(d) else None; z=lambda b:"-" if b is None else "0" if b==0 else "+"
            k=f"{w[0]:06x} n{w[2]} aud{z(at(0x32D57C))} rst{z(at(0x32D584))} dbg{z(at(0x32D58C))}"
        else: k=str(w)
        c[k][r]+=1; C[k][r]+=1
    print(g,{k:dict(v) for k,v in sorted(c.items())})
print("ALL"); [print("  ",k,dict(v)) for k,v in sorted(C.items())]
