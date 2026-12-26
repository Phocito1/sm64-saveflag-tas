import random, struct, sys, hashlib
import numpy as np
import xh_lib as H
from xh_lib import L, HEAD, FAR, R, sym
from xh_render import Render, Quick, LK, FBS, K
from rsp_vk import png
def img(fb): 
    a=np.frombuffer(fb,">u2").reshape(240,320).astype(int); return np.stack([(a>>11&31)<<3,(a>>6&31)<<3,(a>>1&31)<<3],2).astype(np.uint8)
w=H.World(); pl=H.plans()[0]; w.head()
t=w.tail(pl,2260,{2245:1,2250:1,2256:4},HEAD+1)
mid=w.tail_state(t,30)
m=w.m; m.load(mid); m.movie(w.inputs(t)+[R]*300)
V=[]
prev=None
while m.vi<4996:
    m.frame()
    h=[hashlib.md5(m.rdram(a,0x25800)).hexdigest()[:6] for a in FBS]
    if m.vi>4980: print(m.vi,m.polls,h,"rendering",m.u16(sym("sRenderingFramebuffer")), "lak",[round(m.f32(LK+0xC+4*i)) for i in range(3)])
    if m.vi in(4993,): V=[img(m.rdram(a,0x25800)) for a in FBS]
r=Render(w,t)
print("P0",[round(v) for v in struct.unpack(">3f",r.P0)],"vi",m.vi,m.polls,"rf",m.u16(sym("sRenderingFramebuffer")))
for i in range(4):
    k=r.frame(r.P0); m.frame(2)
    print(k,m.vi,m.polls,[hashlib.md5(m.rdram(a,0x25800)).hexdigest()[:6] for a in FBS],[round(m.f32(LK+0xC+4*i)) for i in range(3)], [round(m.f32(0x8033B170+0x3c+4*i)) for i in range(3)])
W=[img(m.rdram(a,0x25800)) for a in FBS]
im=np.concatenate([np.concatenate(V,1),np.concatenate(W,1)],0)
png("runs/xh/dbg.png",im.shape[1],im.shape[0],im.tobytes())
