import random, sys, time
import xh_lib as H
from xh_lib import HEAD, FAR
from xh_why import run
rng=random.Random(int(sys.argv[1])); w=H.Exit(); ok=n=0; import collections; c=collections.Counter()
print("window",w.p.lo,w.p.hi)
for i in range(12):
    r0=rng.randint(2252,2285); pr=H.presses(rng,HEAD+2,r0-1,rng.randint(0,7))
    t0=time.time(); up=2286; x=w.trunk(r0,pr,rng,up); a=time.time()-t0
    if not x: print("no plan"); continue
    v=w.g.t.speed; s=w.g.t.save(); pred=w.p.run(v,up,{},x["dec"])
    for j in range(5):
        dec=x["dec"] if j==0 else w.p.decs(v,up,x["dec"],rng,3)
        if not dec: c["no decs"]+=1; continue
        w.g.t.load(s); t0=time.time(); t=w.finish(dec,H.presses(rng,up+1,2301,2,(4,)),up,r0); b=time.time()-t0; n+=1; ok+=bool(t)
        if t:
            w.plain.movie(w.inputs(t)+[H.R]*100); t0=time.time(); k=run(w); c[k[0]]+=1; e=time.time()-t0
        if j==0: print(i,"r0",r0,"pred",pred,"speed",w.g.t.speed,"x,z",[round(q) for q in w.g.t.pos],bool(t),"trunk s",round(a,2),"finish s",round(b,2),flush=True)
print(ok,n,dict(c),"end s",round(e,2))
