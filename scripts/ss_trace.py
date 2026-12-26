from ss_fight import *
N=pickle.load(open(O/"near.pkl","rb")); m=N64(); c=N["c"]; b=N["b"]
def show(tag,q,c,n):
    last=-1
    while m.polls<c+n:
        m.frame()
        if m.polls!=last and (m.polls-c)%3==0 or m.polls-c<3: print(tag,m.vi,m.polls-c,hex(q[m.polls-1]),hex(m.u32(G+12)),[round(m.f32(G+0x3C+k)) for k in (0,4,8)],m.s16(G+0x2E),"cam",m.s16(m.u32(sym("gCurrentArea"))and (m.u32(m.u32(sym("gCurrentArea"))+0x24)+2)) if 1 else 0,"bow",round(m.f32(b+0xA0)),round(m.f32(b+0xA8)),m.s16(b+0xD6),"tail",[round(m.f32(tail(m)+0xA0+k)) for k in (0,4,8)])
        last=m.polls
q=N["pre"][:c-1]+e[CTL-1:CTL+120]+[0]*50; m.load(N["state"]); m.movie(q); show("new",q,c,42)
m.load(s); m.movie(e); m.frame(9286-m.vi); show("v3 ",e,CTL,42)
