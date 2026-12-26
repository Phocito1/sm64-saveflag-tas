import json,glob,collections
K=collections.defaultdict(collections.Counter); E=collections.Counter(); S=collections.Counter(); T=[]
for g in glob.glob("runs/xh/joint/*.jsonl"):
    for l in open(g):
        if not l.endswith("\n"): continue
        j=json.loads(l); x=j["trunk"]; c=collections.Counter(s[2] for s in j["s"]); T.append((c["std"],x["r0"],len(x["press"])))
        for a,st,k,ad,dec,late in j["s"]:
            K["all"][k]+=1; K["head",j["head"]][k]+=1; K["n dec",len(x["dec"])-2][k]+=1; K["r0",x["r0"]//10][k]+=1; K["late",len(late)][k]+=1; K["presses",len(x["press"])][k]+=1
            for q,b in late.items(): K["at",int(q),b][k]+=1
            for q in (2293,2295,2297,2299): K["back",q,q in dec][k]+=1
            if k=="std":
                if 0x1d4c00<=a<=0x1d5600: E[a]+=1
                else: E["other"]+=1
                S[st]+=1
for k,v in sorted(K.items(),key=str):
    t=sum(v.values())
    if t>40: print(k,t,"std %.2f none %.2f"%(v["std"]/t,v["none"]/t))
print("ends",len(E),E.most_common(25)); print("states",len(S),[(k and k[:5],v) for k,v in S.most_common(12)])
print("std per trunk of 20",sorted(collections.Counter(t[0] for t in T).items()))
