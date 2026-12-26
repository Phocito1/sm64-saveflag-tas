"""S-11: test of the short setup (S-05/S-06 head) in ii8: does it derail, list ends, states, picture equal to rr?  python scripts/ss8_test.py <count> <seed>"""
import ss_ii8, time, random, sys, json
t=time.time()
import sh_lib as H
from sh_lib import L, D
w=H.World("none"); print("world",round(time.time()-t,1),"s HEAD",L.HEAD,flush=True)
E=L.Eval(); E.ev.add(*L.P_first())
rows=[json.loads(l) for l in open(D/"calib.1.jsonl")]
random.Random(int(sys.argv[2])).shuffle(rows)
for q in rows[:int(sys.argv[1])]:
    t=time.time(); ln=len(q["tail"]); w.plain.load(w.g.s[0])
    st=w.tail_state(q["tail"],ln-17); t1=time.time(); b=w.sound(st,q["tail"]); t2=time.time(); k=None
    if b and b[1]:
        i,k=E.add(b[1])
    a=w.play(None if 0 else st,q["tail"],cap=60)
    print("rr",q["end"],q["st"],q["pic"],"alive",q["alive"],"| ii8",b and hex(b[0]),k,a and (a["pic"],hex(a["end"]),a["alive"],a["wr"][:2]),"s",round(t1-t,1),round(t2-t1,1),round(time.time()-t2,1),flush=True)
