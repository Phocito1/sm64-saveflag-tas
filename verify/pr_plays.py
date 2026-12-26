"""Does the pixel model give the write of real input plays? Own picture source: memory dump of my own power-on trace (console_run_3), plus the plays kept by the tracks (their pictures, my model)."""
import sys
src=open("verify/pr_model.py").read().split("# 1. sample")[0]; exec(src.replace("__file__","'C:/data/N64/verify/pr_model.py'"))
pre=open("runs/pr_review/tr_deep0.json.mem","rb").read()[:0x400000]; print("my own dump:",[hex(v) for v in model(pre[FB:FB+0x25800],0,0x1D1C18)])
P={}
for g in ("runs/rf/cams.*.jsonl","runs/rf/multi.*.jsonl","runs/cs/cams.*.jsonl","runs/rf/fplaces.*.jsonl","runs/sr/places.*.jsonl"):
    for p in glob.glob(g):
        for l in open(p):
            if l.endswith("\n"):
                q=json.loads(l)
                if "fb" in q and q["pic"] not in P: P[q["pic"]]=zlib.decompress(bytes.fromhex(q["fb"]))
def walk(o):
    if isinstance(o,dict):
        if "wr" in o and "end" in o and "pic" in o: yield o
        for v in o.values(): yield from walk(v)
    elif isinstance(o,list):
        for v in o: yield from walk(v)
c=collections.Counter(); D2=set(); diff=[]
for d in ("cs","sr","sv","rf"):
    for p in glob.glob(f"runs/{d}/**/*.jsonl",recursive=True):
        if os.path.getsize(p)>60e6 or "pics." in p: continue
        for l in open(p):
            if '"wr"' not in l: continue
            try: r=json.loads(l)
            except ValueError: continue
            for q in walk(r):
                E=q["end"]; E=int(E,16) if isinstance(E,str) else E
                if not E: continue
                if q["pic"] not in P: c[d,"picture not kept"]+=1; continue
                z=model(P[q["pic"]],0,E); w=[x for x in q["wr"] if x[3]==0]
                if z is None: c[d,"model: other handler",("write logged" if w else "none")]+=1; continue
                if z=="out": c[d,"out"]+=1; continue
                T,s,L=z; k=((L-1)&0xFF8)+8; n=(L-1)>>12; same=any((x[0],x[1],x[2])==(T,k,n) for x in w); c[d,"same" if same else "different" if w else "nothing logged"]+=1
                if same: D2.add((q["pic"],E,T))
                elif w: diff.append((p,q["pic"],hex(E),[hex(v) for v in z],w[:2]))
print(*sorted(c.items(),key=str),sep="\n"); print("different combinations of picture and list end behind 'same':",len(D2)); print(diff[:5])
