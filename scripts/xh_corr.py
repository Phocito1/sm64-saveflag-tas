import json,glob,collections,itertools
T=[]
for g in glob.glob("runs/xh/joint/*.jsonl"):
    for l in open(g):
        if l.endswith("\n"): T.append(json.loads(l))
G=collections.Counter(); ok=lambda s: s[2]=="std" and 0x1d4c00<=s[0]<=0x1d5600
for j in T:
    for s in j["s"]:
        if ok(s): G[s[0]]+=1
N=sum(G.values()); print("trunks",len(T),"std in range",N,"ends",len(G))
pg=sum(v*(v-1) for v in G.values())/(N*(N-1)); print("P(two std equal) global",pg)
for tol in (0,8,16,32,64):
    a=b=0
    for j in T:
        e=[s[0] for s in j["s"] if ok(s)]
        for x,y in itertools.combinations(e,2): b+=1; a+=abs(x-y)<=tol
    ga=sum(v*w for x,v in G.items() for y,w in G.items() if abs(x-y)<=tol)-N
    print("tol",tol,"in trunk",a/max(b,1),b,"global",ga/(N*(N-1)))
# effect of identical late buttons / decs
P=collections.defaultdict(list)
for j in T:
    for s in j["s"]:
        P[len(s[5]), max([int(q) for q in s[5]],default=0)].append(s[2])
# distinct kinds conditioned on the last landing pattern
h=collections.Counter(e//0x80*0x80 for e in G.elements()); print({hex(k):v for k,v in sorted(h.items())})
# does same dec & differing late keep the kind?
same=collections.Counter()
for j in T:
    for x,y in itertools.combinations(j["s"],2):
        if x[4]==y[4]:
            d={q for q in set(x[5])|set(y[5]) if x[5].get(q)!=y[5].get(q)}
            f=min(map(int,d)) if d else 9999
            same[f//4*4 if d else "none", x[2]==y[2], x[0]==y[0] and ok(x)]+=1
for k,v in sorted(same.items(),key=str): print(k,v)
import os; print(os.cpu_count())
