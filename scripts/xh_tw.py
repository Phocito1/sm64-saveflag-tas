import random, time, sys
import xh_lib as H
from xh_lib import HEAD, sym
from n64 import A, Z
from xh_render import LK
rng, w = random.Random(9), H.Exit(); p = w.plain
def slow(cam,last):
    w.head(); o=[]
    for q in range(HEAD+1,last+1): w.go(q,cam.get(q,0)); o.append(p.read(LK+0xC,12))
    return o
S0=None
def fast(cam,last):
    global S0
    w.head()
    p.movie(w.g.e[:HEAD]+[(Z|cam.get(q,0)|(A if q<=2300 and (q-HEAD)%2 else 0))<<16 for q in range(HEAD+1,last+3)])
    o=[]
    for q in range(HEAD+1,last+1):
        p.frame(2); o.append(p.read(LK+0xC,12))
    return o
J=[(H.presses(rng,HEAD+2,2286,rng.randint(0,9),(4,2,1,1,2)),2288) for _ in range(12)]
t=time.time(); a=[slow(*j) for j in J]; t1=time.time(); b=[fast(*j) for j in J]; t2=time.time()
print("slow",(t1-t)/12,"fast",(t2-t1)/12, "same", sum(x==y for x,y in zip(a,b)), [next((i for i,(m,n) in enumerate(zip(x,y)) if m!=n),-1) for x,y in zip(a,b)], w.g.t.m.polls)
t=time.time(); [w.head() for _ in range(20)]; print("head",(time.time()-t)/20)
