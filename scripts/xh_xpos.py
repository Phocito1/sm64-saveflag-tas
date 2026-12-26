import random, sys
import xh_lib as H
from xh_lib import HEAD
rng, w = random.Random(5), H.Exit()
def show(name,sg):
    w.head(); o=[(round(w.g.t.pos[0],3),round(w.g.t.speed,2))]
    for q in range(HEAD+1,HEAD+18):
        w.go(q,0,sg.get(q,0)); o.append(round(w.g.t.pos[0],3))
    print(name,o)
show("none",{})
for q in range(HEAD+1,HEAD+8,2):
    for d in (1.5,.7,-.7,-1.5): show((q-HEAD,d),{q:d})
for i in range(6): show("rnd",{q:rng.uniform(-1.5,1.5) for q in range(HEAD+1,2256,2)})
