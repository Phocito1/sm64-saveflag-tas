"""Colour limit with far more pictures than the author's sample: every kept 'fast' picture and every 4th strip. Which pairs of pixels sum to the low halves?"""
import glob,json,zlib,time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
t0=time.time(); H={}
def rd(p,recs):
    b=open(p.replace(".jsonl",".bin"),"rb"); h=np.zeros(65536,np.int64); n=0
    for off,ln in recs:
        b.seek(off)
        try: s=zlib.decompress(b.read(ln))
        except zlib.error: continue
        h+=np.bincount(np.frombuffer(s[:len(s)&~1],">u2"),minlength=65536); n+=1
    return h,n
jobs=[]
for p in sorted(glob.glob("runs/ss/strips.*.jsonl")): q=[json.loads(l) for l in open(p).read().split("\n")[:-1]][::4]; jobs.append(("strips",p,[(x[4],x[5]) for x in q]))
for p in sorted(glob.glob("runs/fast/pics.*.jsonl")): q=[json.loads(l) for l in open(p).read().split("\n")[:-1]]; jobs.append(("fast",p,[(x["off"],x["len"]) for x in q]))
N={}
with ThreadPoolExecutor(3) as ex:
    for (k,_,_),(h,n) in zip(jobs,ex.map(lambda j: rd(j[1],j[2]),jobs)): H[k]=H.get(k,0)+h; N[k]=N.get(k,0)+n
rgb=lambda v:(v>>11,v>>6&31,v>>1&31,v&1)
for k,h in H.items():
    nz=np.nonzero(h)[0]; tot=float(h.sum()); print(k,"pictures",N[k],"colours",len(nz))
    for lo in (0xD568,0xD570,0xD578,0xD580,0xD588):
        c=0; pr=0.0; best=(0,)
        for v in range(lo,lo+8):
            o=(v-nz)&0xFFFF; w=h[o]; g=w>0; c+=int(g.sum()); pr+=float((h[nz[g]].astype(float)*w[g]).sum())/tot**2
            if g.any(): i=int(np.argmax(np.where(g,np.minimum(h[nz],w),0))); best=max(best,(int(min(h[nz[i]],w[i])),rgb(int(nz[i])),rgb(int(o[i]))))
        print("  ",hex(lo),"pairs",c,"chance %.2e"%pr,"best",best)
print("seconds",round(time.time()-t0))
