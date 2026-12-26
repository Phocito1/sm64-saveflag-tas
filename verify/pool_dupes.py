"""Review of N-05: how independent are the real-game outcomes, and which tasks is the model check made of. Reads only."""
import json, collections, glob, re
for pat in ("runs/pool/vary.[12].jsonl","runs/pool/vary18.*.jsonl"):
    n=ok=later=0; full=collections.Counter(); st=collections.Counter(); okl=0; allw=collections.Counter(); per=collections.defaultdict(set); trunc=0; nts=collections.Counter()
    for f in glob.glob(pat):
        for l in open(f):
            r=json.loads(l)
            if "HIT" in r: print("HIT",l[:200]); continue
            n+=1; ok+=r["ok"]; later+=r["nt"]-1; w=tuple(sorted({(a,k) for a,_,k in r["w"]})); lw=tuple(sorted({a for a,k in w if k})); nts[r["nt"]]+=1
            st[(r["line"],r["nt"],w)]+=1; trunc+=r["nw"]>40
            if lw: full[lw]+=1; okl+=r["ok"]; per[r["line"]].add(lw); allw.update(set(lw))
    print(pat,"outcomes",n,"ok",ok,"later tasks",later,"distinct (trigger, tasks, write set)",len(st),"outcomes with later writes",sum(full.values()),"of these still running",okl,"distinct later write sets",len(full),"distinct later addresses",len(allw),"cut lists",trunc)
    print("  most common later addresses",[(hex(a),c) for a,c in allw.most_common(14)])
    print("  tasks per outcome",sorted(nts.items()))
for f in ("check_fast","check_cap2"):
    L=[l.split() for l in open(f"runs/pool/{f}.txt") if re.match(r"\S+ \d+ \d+ ares",l)]
    first={}; k=collections.Counter(); sig=set()
    for q in L:
        if q[0] in first or True:
            t="first" if q[0] not in first else "later"; first[q[0]]=1
            v="DIFF" if "DIFF" in q else "cut" if "OK-until-cut" in q else "OK"; k[t,v]+=1; sig.add((t,q[4],q[6],q[q.index("instr")+1],v))
    print(f,dict(k),"distinct by DMA and instruction count",collections.Counter((a,e) for a,_,_,_,e in sig))
