import json,glob,collections,struct
G=glob.glob("runs/xh/why.?.*.jsonl")
J=[]; tr=collections.defaultdict(list)
for g in G:
    for l in open(g):
        if l.endswith("\n"):
            j=json.loads(l); J.append(j); tr[g[-11:-6],j["v"]].append((j["kind"],hex(j["a"])[4:],str(j["st"])[:4]))
print(len(J), collections.Counter(j["kind"] for j in J))
def note(j):
    if not j["notes"] or not j["bad"]: return None
    n=j["notes"][0]; r=bytes.fromhex(n[1]); return dict(i=n[0],pos=struct.unpack_from(">i",r,0x14)[0],snd=r[0x24:0x28].hex(),freq=round(struct.unpack_from(">f",r,0x38)[0],3),dma=r[3],pr=r[5],fl=r[0],n=len(j["notes"]),nb=len(j["bad"][1]),adsr=struct.unpack_from(">h",r,8)[0], idx=j["bad"][1][0][0]//20 if j["bad"][1] else None)
for key in ("snd","pos","freq","fl","n","nb","adsr","idx"):
    T=collections.defaultdict(collections.Counter)
    for j in J:
        a=note(j)
        if a: T[a[key]][j["kind"]]+=1
    print(key,{k:dict(v) for k,v in sorted(T.items(),key=lambda q:-sum(q[1].values()))[:14]})
T=collections.defaultdict(collections.Counter)
for j in J:
    d=tuple(q for q in j["dec"] if q>=2295); T[d][j["kind"]]+=1
print("dec",{k:dict(v) for k,v in T.items()})
for k in range(2290,2303):
    print("C at",k,{c:dict(collections.Counter(j["kind"] for j in J if j["late"].get(str(k))==c)) for c in (8,4,2,1)})
for k,v in list(tr.items())[:14]: print(k,[x[1:] if x[0]=="std" else x[0] for x in v])
S=collections.Counter(j["st"] for j in J if j["st"]); E=collections.Counter(j["a"] for j in J if j["kind"]=="std")
print("std",sum(E.values()),"states",len(S),S.most_common(10),"ends",len(E),[(hex(a),b) for a,b in E.most_common(10)])
O=collections.Counter(hex(j["a"]) for j in J if j["kind"]=="odd"); print(O.most_common(20))
