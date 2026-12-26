"""S-08, offline: does the first write of the derailed task depend on the RSP state? python scripts/xh_statedep.py"""
import random, sys, collections, struct, time
import xh_lib as H
from xh_lib import L, D, HEAD
from xh_render import Render, LK
C = L.C
w=H.World(); P=H.plans(); rng=random.Random(7); w.head()
t=w.tail(P[0],2260,{2245:1,2250:1,2256:4},HEAD+1)
Ps=[]
while len(Ps)<150:
    pr=H.presses(rng,HEAD+2,2290,rng.randint(0,8),(4,2,1,1,2)); w.head()
    for q in range(HEAD+1,2297):
        w.walk(P[0],9999,pr,q,q)
        if q>=HEAD+2 and rng.random()<.2: Ps.append(w.plain.read(LK+0xC,12))
r=Render(w,t); F=[bytes(640*H.ROW0)+x+bytes(L.FBN-640*H.ROW1) for x in r.many(Ps)]
import pickle; pickle.dump(F,open(D/"testpics.pkl","wb"))
E=L.Eval(); E.ev.add(*L.P_first())
good=[]
for p in sorted((D/"jstates").glob("*.z")):
    i=E.load(p.read_bytes()); e=E.ev.info(i)[0]
    if 0x1D4C00<=e<=0x1D5600: good.append((p.stem[:5],i,e))
print("states with a normal list end",len(good),"list ends",len({g[2] for g in good}))
rng.shuffle(good); S=good[:16]
o=(C.c_uint32*(8*400))()
same=collections.Counter(); wr=collections.Counter()
for z in range(400):
    f=rng.choice(F); e=rng.choice(good)[2]
    res=[]
    for k,i,_ in S:
        n=E.d.pe_trace(i,f,e,o,400)
        x=[(o[8*j+1],o[8*j+3],o[8*j+4]) for j in range(n) if o[8*j]]
        res.append(x[0] if x else None)
    c=collections.Counter(res).most_common(1)[0]
    same[c[1]]+=1
    for x in res: wr["none" if x is None else "low" if x[0]&0xffffff<0x400000 else "high"]+=1
print("how many of 16 states agree on the first write:",sorted(same.items()),dict(wr))
