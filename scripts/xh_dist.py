import glob,json,random,struct
import numpy as np
import xh_lib as H
from xh_lib import D,HEAD,RB
from xh_render import LK
rng,w=random.Random(4),H.Exit(); p=[]
for g in glob.glob(str(D/f"hot.{H.TAG}.*.jsonl")): p+=[json.loads(l) for l in open(g) if l.endswith("\n")]
p.sort(key=lambda q:-q[0]); p=p[::max(1,len(p)//40)][:6]
def P(c,r0):
    w.head(); 
    for q in range(HEAD+1,r0): w.go(q,c.get(q,0))
    return np.array(struct.unpack(">3f",w.plain.read(LK+0xC,12)))
for g,r0,c,p0 in p:
    c={int(a):b for a,b in c.items()}; base=P(c,r0); print("score",g,"r0",r0,base.round(1),"buttons",sorted(c.items()))
    for name,lo,hi in (("late 1-8",1,8),("9-18",9,18),("19-30",19,30),("31-45",31,45)):
        for kind in ("pulse","C move"):
            o=[]
            for _ in range(7):
                d=dict(c)
                if kind=="pulse":
                    q=r0-rng.randint(lo,hi)
                    if q<HEAD+2: continue
                    for i in range(q,min(q+rng.choice((1,2,3)),r0)): d[i]=d.get(i,0)^RB
                else:
                    z=[q for q in d if d[q]&15 and lo<=r0-q<=hi]
                    if not z: continue
                    q=rng.choice(z); b=d[q]&15; d[q]&=~15; q2=q+rng.choice((-1,1)); d[q2]=d.get(q2,0)|b
                o.append(round(float(np.abs(P(d,r0)-base).max()),1))
            if o: print("   ",name,kind,sorted(o))
