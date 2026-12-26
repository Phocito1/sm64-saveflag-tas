import sys,time,json,pickle
sys.argv=["x"]
from rob_lib import *
import m64lib
m=console("ii",log=False); base=pickle.loads(open("runs/rob/head_ii.state","rb").read()); m.frame()
head=m64lib.headset()[:HEAD]; j=json.loads(open("runs/rob/tails.jsonl").readline()); t=[int(v,16) for v in j["tail"]]
def T(s,t0): print(s,round(time.time()-t0,3),flush=True)
t0=time.time(); m.load(base); T("load",t0)
m.movie(head+t+[R]*400); t0=time.time(); v=m.vi
while m.polls<HEAD+len(t)-18: m.frame()
T(f"to L-18, {m.vi-v} VI",t0)
t0=time.time(); s=m.save(); T("save",t0); t0=time.time(); m.load(s); T("load",t0)
m.dma_log(True)
for i in range(45):
    t0=time.time(); m.frame(); o=[x for x in m.dma_log(True) if x[4]]; T(f"vi {m.vi} polls {m.polls} of {HEAD+len(t)} odd {len(o)} halted {m.rsp_reg(33)}",t0)
