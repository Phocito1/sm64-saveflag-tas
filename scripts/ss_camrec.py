import random, sys
import sh_lib as H
from sh_lib import L
from ss_face import *
import ss_foc as FO
w=H.World("none"); pl=plans()[0]; g=w.g; m=w.plain; rng=random.Random(3)
import pickle; out=[]
for i in range(8):
    cam=H.cams(rng,H.BASE+2,2223,.85); g.t.load(g.s); g.start=len(g.t.log); rec=[]
    for q in range(H.BASE+1,2224):
        rec.append((q-1,FO.look2(m))); w.leg(pl,9999,cam,q-1,q)
    out.append((cam,rec))
pickle.dump(out,open("runs/ss/camrec.pkl","wb"))
cam,rec=out[0]; print(cam)
for q,r in rec[:26]: print(q,r["p"],[round(v,3) for v in r["cpos"]],[round(v,3) for v in r["P"]],round(r["pan"],3))
