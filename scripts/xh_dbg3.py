import random, sys
import numpy as np
import xh_lib as H
from xh_lib import HEAD
import xh_render as X
from xh_dbg0 import img
from rsp_vk import png
w, rng, t = H.Exit(), random.Random(3), None
while not t:
    x = w.trunk(2260, {2245: 1, 2250: 1, 2256: 4}, rng, 2284); t = x and w.finish(x["dec"], {}, 2284, 2260)
Ps=[]
w.head()
for q in range(HEAD+1,2289):
    if q>HEAD+11 and q%6==0: Ps.append(w.plain.read(X.LK+0xC,12))
    w.walk(dict(signs=[],dec=[]),9999,{2250:1,2256:1,2263:4,2270:2},q,q)
A=X.Render(w,t).many(Ps,0,240); r=X.Fast(w,t); B=r.many(Ps,0,240)
print([hex(a) for a,_ in r.words][:200:5])
# one frame each but full restore
r2=X.Render(w,t); out=[];last=None
for P in Ps+[r2.P0]:
    k=r2.frame(P)
    if last is not None: out.append(w.m.rdram(X.FBS[last],640*240))
    last=k
im=np.concatenate([np.concatenate([img(x) for x in V[:6]],1) for V in (A,B,out)],0)
png("runs/xh/dbg3.png",im.shape[1],im.shape[0],im.tobytes())
