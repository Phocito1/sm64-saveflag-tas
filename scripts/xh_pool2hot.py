import glob,json,struct,sys
import xh_lib as H
from xh_lib import D,HEAD
from xh_render import LK
w=H.Exit(); p=[]
for g in glob.glob(str(D/f"pool.{H.TAG}.*.jsonl")): p+=[json.loads(l) for l in open(g) if l.endswith("\n")]
p.sort(key=lambda q:-q[0]); o=open(D/f"hot.{H.TAG}.0.jsonl","w"); had=set()
for g,r0,c in p[:250]:
    k=round(g,3),r0
    if k in had: continue
    had.add(k); c={int(a):b for a,b in c.items()}; w.head()
    for q in range(HEAD+1,r0): w.go(q,c.get(q,0))
    o.write(json.dumps([g,r0,{str(a):b for a,b in c.items()},struct.unpack(">3f",w.plain.read(LK+0xC,12))])+"\n")
print(H.TAG,len(had))
