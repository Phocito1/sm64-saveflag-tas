import json,zlib,os,glob,random,sys
import numpy as np
sys.argv=["x"]
src=open("verify/pr_model.py").read().split("# 1. sample")[0]; exec(src.replace("__file__","'C:/data/N64/verify/pr_model.py'"))
names=json.load(open(D/"names.ss.json")); ev=np.load(D/"ev.ss.npy"); o=np.argsort(ev[:,0],kind="stable"); ev=ev[o]; start=np.searchsorted(ev[:,0],np.arange(len(names)+1))
idx={n[0]:i for i,n in enumerate(names)}; ENDS=list(range(0x1D1A00,0x1D2600,8))+list(range(0x1D4F00,0x1D5900,8)); rng=random.Random(5); k=0; tot=bad=same=0
for p in sorted(glob.glob("runs/ss/strips.*.jsonl")):
    b=open(p.replace(".jsonl",".bin"),"rb"); ls=open(p).read().split("\n")[:-1]
    for l in rng.sample(ls,min(12,len(ls))):
        q=json.loads(l); i=idx.get(q[0]); n=names[i]
        if n[1]!=os.path.basename(p): continue
        b.seek(q[4]); s=zlib.decompress(b.read(q[5])); same+=1
        mine={(E,*x) for E in ENDS for x in [model(s,160,E)] if x and x!="out"}; th={tuple(x) for x in ev[start[i]:start[i+1],1:5].tolist()}; tot+=len(th); bad+=len(mine^th)
        if mine!=th and k<6: k+=1; print(p,n,"len",len(s),"mine",len(mine),"their",len(th),"only mine",[tuple(map(hex,x)) for x in sorted(mine-th)[:2]],"only theirs",[tuple(map(hex,x)) for x in sorted(th-mine)[:2]])
print("strips",same,"copies",tot,"different",bad)
