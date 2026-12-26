import json,glob,collections
B=collections.defaultdict(collections.Counter); 
for g in glob.glob("runs/xh/why.*.jsonl"):
    for l in open(g):
        if not l.endswith("\n"): continue
        j=json.loads(l); b=j.get("bad")
        if not b or not b[1]: continue
        i,n,_=b[1][0]; k=j["kind"]
        B["base",b[0]][k]+=1; B["left",(n-i)//100][k]+=1; B["i",i//50][k]+=1; B["n",n//50][k]+=1; B["note",j["notes"][0][0] if j["notes"] else -1][k]+=1
        s=b[1][0][2][5]; B["next",s][k]+=1; B["nbad",len(b[1])][k]+=1
        B["words",tuple(b[1][0][2][6:8])][k]+=1
for q,v in sorted(B.items(),key=str):
    t=sum(v.values())
    if t>=20: print(q,t,{k:round(v[k]/t,2) for k in ("std","odd","none")})
