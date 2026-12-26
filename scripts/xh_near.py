import json,glob,collections,itertools
T=[json.loads(l) for g in glob.glob("runs/xh/two.*.jsonl") for l in open(g)]
C=collections.defaultdict(list)
for j in T:
    for x,y in itertools.combinations(j["s"],2):
        d={int(q) for q in set(x[5])|set(y[5]) if x[5].get(q)!=y[5].get(q)}|(set(x[4])^set(y[4]))
        if d: C[min(d)//3*3].append((abs(x[2]-y[2]),x[0],y[0]))
for k,v in sorted(C.items()):
    n=len(v); near=[a for a in v if a[0]<=64]; nz=[a for a in near if a[0]]
    print(k,n,"same %.3f"%(sum(a[0]==0 for a in v)/n),"1..64 %.3f"%(len(nz)/n),"65..160 %.3f"%(sum(64<a[0]<=160 for a in v)/n),"P(std|other std) %.2f"%(sum(a[1]==a[2]=="std" for a in v)*2/max(1,sum((a[1]=="std")+(a[2]=="std") for a in v))))
