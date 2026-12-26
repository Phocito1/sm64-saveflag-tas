import sys; sys.path.insert(0,"scripts")
from pc_lib import *
import random
src=open("verify/pr_model.py").read().split("# 1. sample")[0]; exec(src.replace("__file__","'C:/data/N64/verify/pr_model.py'"))
names=json.load(open(D/"names.ss.json")); ev=np.load(D/"ev.ss.npy"); o=np.argsort(ev[:,0],kind="stable"); ev=ev[o]; start=np.searchsorted(ev[:,0],np.arange(len(names)+1))
idx={n[0]:i for i,n in enumerate(names)}; rng=random.Random(5); c=collections.Counter(); dll=0; dup=collections.Counter()
for p in sorted(glob.glob("runs/ss/strips.*.jsonl")):
    b=open(p.replace(".jsonl",".bin"),"rb"); ls=[json.loads(l) for l in open(p).read().split("\n")[:-1]]; first={}
    for q in ls: first.setdefault(q[0],q[4])
    for q in rng.sample(ls,min(30,len(ls))):
        i=idx.get(q[0]); n=names[i]
        if n[1]!=os.path.basename(p): c["other file"]+=1; continue
        b.seek(q[4]); s=zlib.decompress(b.read(q[5])); dl=[]
        for E in ENDS:
            a=one(s,160,E); z=model(s,160,E); a=a and (a["T"],a["src"],a["L"]); z=None if z=="out" else z
            dll+=a!=z
            if a: dl.append((E,*a))
        th={tuple(x) for x in ev[start[i]:start[i+1],1:5].tolist()}
        b.seek(first[q[0]]); 
        c["first copy" if first[q[0]]==q[4] else "later copy of the same id", "equal" if set(dl)==th else "differs", "same cam" if n[4]==q[3] else "other cam/ids"]+=1
print("DLL vs mine differ",dll); print(c)
