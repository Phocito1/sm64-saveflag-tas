import sys,json,time,glob
import fast_lib as L
w=L.World(); E=L.Eval(); E.ev.add(*L.P_first()); T=[0]*5
Q=[json.loads(l) for l in open(glob.glob("runs/fast/pics.27?.jsonl")[0])][:12]; ok=0
for q in Q:
    pl=dict(q["plan"]); pl["signs"]={int(k):v for k,v in pl["signs"].items()}
    t=time.time(); x=w.make(pl,q["r0"],q["kick"],{int(k):v for k,v in q["cam"].items()}); T[0]+=time.time()-t
    if not x: continue
    ln=len(x[0]); r=[]
    for i,st in enumerate((None,w.early)):
        t=time.time(); s=w.tail_state(x[0],ln-19,st); T[1+i]+=time.time()-t; t=time.time(); a=w.sound(s,x[0]); T[3]+=time.time()-t; r.append(a and (a[0],E.add(a[1])[1]))
    ok+=r[0]==r[1]; print(r, x[0]==q["tail"])
print("same",ok,"of",len(Q),[round(v/len(Q),2) for v in T])
