import glob, json, random, sys, struct
import numpy as np
import xh_lib as H
from xh_lib import L, D, HEAD, FAR, R
from xh_render import Render, LK
rng, w = random.Random(5), H.Exit()
f=lambda b: [round(v,3) for v in struct.unpack(">3f",b)]
J=[json.loads(l) for g in glob.glob(str(D / f"fplaces.{H.TAG}.*.jsonl")) for l in open(g)][:3]
rd=None
for j in J:
    cam={int(a): b for a, b in j["cam"].items()}
    # as in xh_fast
    w.head(); w.walk(dict(signs=[],dec=[]), 9999, cam, HEAD+1, j["r0"]-1); pf=w.plain.read(LK+0xC,12); mf=w.g.t.pos
    x=None
    while not x: x=w.trunk(j["r0"],cam,rng,j["r0"]-1)
    pt=w.plain.read(LK+0xC,12); mt=w.g.t.pos
    UP=max(j["r0"],2278); x=None
    while not x: x=w.trunk(j["r0"],cam,rng,UP)
    p2=w.plain.read(LK+0xC,12); s=w.g.t.save(); t=w.finish(x["dec"],{},UP,j["r0"])
    w.plain.load(w.tail_state(t,2300-HEAD)); w.plain.frame(); p3=w.plain.read(LK+0xC,12)
    m=w.m; m.load(s[0]); m.movie(w.inputs(t)+[R]*300); o=[]
    while m.vi<4996:
        m.frame()
        if m.vi>=4990: o.append((m.vi,H.pic(m.rdram(L.FB1,L.FBN))))
    if rd is None: rd=Render(w,t); rd.many([rd.P0]*2)
    d=[H.pic(bytes(640*H.ROW0)+q+bytes(L.FBN)) for q in rd.many([bytes.fromhex(j["P"]),p3])]
    print(j["pic"],"r0",j["r0"],"\n want",f(bytes.fromhex(j["P"])),"fastwalk",f(pf),"trunk",f(pt),"at UP",f(p2),"end",f(p3),"\n mario",mf,mt,"\n real",o,"drawn(P), drawn(end)",d,flush=True)
