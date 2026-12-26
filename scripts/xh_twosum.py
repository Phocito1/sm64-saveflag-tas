import json,glob,collections,itertools
c=collections.Counter(); T=[json.loads(l) for g in glob.glob("runs/xh/two.*.jsonl") for l in open(g)]
off=collections.Counter()
for j in T:
    for s in j["s"]:
        c[s[0]]+=1
        if s[0]=="std": off[s[1]-s[2]]+=1
print("trunks",len(T),c,"std: a - list end",off.most_common(5))
same=collections.defaultdict(lambda:[0,0,0])
for j in T:
    for x,y in itertools.combinations(j["s"],2):
        d={int(q) for q in set(x[5])|set(y[5]) if x[5].get(q)!=y[5].get(q)}
        e=set(x[4])^set(y[4])
        k=("dec same" if not e else "dec %d"%min(e)[0:0] if False else "dec differs") if not e else "dec differs", ("late same" if not d else "late from %d"%(min(d)//4*4))
        v=same[k]; v[0]+=1; v[1]+=x[2]==y[2]; v[2]+=x[2]==y[2] and x[0]!=y[0]
for k,v in sorted(same.items()): print(k,"pairs",v[0],"same end %.2f"%(v[1]/v[0]),"of these other kind %.2f"%(v[2]/max(v[1],1)))
for j in T[:6]: print([(s[0][0],hex(s[2])) for s in j["s"]])
