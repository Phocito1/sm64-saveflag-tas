import time, random, json, struct, pickle, sys
import sh_lib as H
from sh_lib import L, D
from ss_face import *
from n64 import symbols
S=symbols(); print([k for k in S if "Pan" in k][:10])
PAN=S["sPanDistance"]; w=H.World("none"); F=Face(w); no=int(sys.argv[1]); pl=plans()[no]; g=w.g; m=w.plain; rng=random.Random(5+no); out=[]
fl=lambda a,n=3: struct.unpack(">%df"%n,m.read(a,4*n))
t0=time.time()
while time.time()-t0<float(sys.argv[2]):
    cam, r0 = H.cams(rng, H.BASE + 2, 2223, .85), rng.randint(H.BASE + 12, 2223); cam={k:v for k,v in cam.items() if k<r0}
    # pan and camera place at the poll of R (as in the walk of ss_draw)
    g.t.load(g.s); g.start=len(g.t.log); w.leg(pl,9999,cam,H.BASE,r0-1); a=(fl(LK+0xC),fl(PAN,1)[0],fl(GM+0x3C),m.u16(GM+0x2E),m.u16(m.u32(GCAM)+2))
    g.prefix(pl,r0,cam); b=(fl(LK+0xC),fl(PAN,1)[0],fl(GM+0x3C),F.yaw()); r=F.reach(F.yaw())
    if not r: continue
    t=F.branch(pl,r[0])
    if not t: continue
    x=look(w,t); out.append((r0,a,b,struct.unpack(">3f",x[0]),struct.unpack(">3f",m.read(LK,12)),x[3],fl(PAN,1)[0]))
pickle.dump(out,open(O/f"foc.{no}.pkl","wb")); print(len(out))
for q in out[:12]: print(q)
