import random, struct, sys, hashlib
import numpy as np
import xh_lib as H
from xh_lib import L, HEAD, FAR, R, sym
from xh_render import Render, Quick, LK, FBS, K
from xh_dbg0 import img
from rsp_vk import png
w=H.World(); P=H.plans(); rng=random.Random(3); w.head()
t=w.tail(P[0],2260,{2245:1,2250:1,2256:4},HEAD+1)
Ps=[]
for i in range(24):
    r0=rng.randint(HEAD+3,2295); pr=H.presses(rng,HEAD+2,r0-1,rng.randint(0,8),(4,2,1,1,2)); w.head()
    w.walk(P[0],r0,pr,HEAD+1,r0); w.plain.frame(); Ps.append((w.plain.read(LK+0xC,12),r0))
r=Render(w,t)
F=r.many([p for p,_ in Ps],0,240)
rows=[np.concatenate([img(x) for x in F[i:i+6]],1) for i in range(0,24,6)]
im=np.concatenate(rows,0); im[:,::1]
png("runs/xh/dbg2.png",im.shape[1],im.shape[0],im.tobytes())
for (p,r0),x in zip(Ps,F):
    a=np.frombuffer(x[640*188:640*200],">u2"); u,c=np.unique(a,return_counts=True); print(r0,[round(v) for v in struct.unpack(">3f",p)],len(u),"colours, black",int((a==1).sum()))
