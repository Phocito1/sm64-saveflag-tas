from ss_shift import *
import sys
m=N64(); m.load(s); m.movie(e); m.frame(9290-m.vi); b=bowser(m); h=None
from ss_fight import rel
while m.vi<11030:
    if m.u32(G+12) in (0x390,) and m.vi%8==0: print('grab', m.polls-4393, rel(m,b), m.s16(b+0xD6))
    if False: pass
    m.frame(); x=(m.u32(b+0x184), m.u32(b+0x14C))
    if x!=h: print(m.vi,m.polls,m.polls-4393,"hp",x[0],"act",x[1],"bowser",round(m.f32(b+0xA0)),round(m.f32(b+0xA4)),round(m.f32(b+0xA8)),"dist",round(m.f32(b+0x15C))); h=x

