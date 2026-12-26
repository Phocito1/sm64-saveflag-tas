"""Review of N-05: recount the C runs per task, per write length and with length-aware target slots. Reads only."""
import collections, numpy as np, pathlib
R=pathlib.Path(r"C:\data\N64\runs\pool")
DT=np.dtype([("run","<u4"),("base","<u2"),("donor","<u2"),("dram","<u4"),("sp","<u4"),("length","<u2"),("count","<u2"),("skip","<u2"),("flags","<u2"),("data","u1",24)])
rec=[];B={};runs=0
for i,p in enumerate(("C21","C22","C23")):
    r=np.fromfile(R/(p+".rec"),DT); r["run"]+=i<<26; rec.append(r)
    for l in open(R/(p+".txt")):
        if l.startswith("BASE"):
            q=l.split(); b=B.setdefault(int(q[1]),[q[2],0,0,0]); b[1]+=int(q[4]); b[2]+=int(q[6]); b[3]+=int(q[8]); runs+=int(q[4])
r=np.concatenate(rec); d=r["dram"]; r=r[(d>=0x8000)&~((d>=0x1D7000)&(d<0x1D8E00))&(r["count"]==1)]
_,u=np.unique((r["run"].astype(np.uint64)<<np.uint64(22))|r["dram"],return_index=True); r=r[u]
a,n=np.unique(r["dram"],return_counts=True); hot=a[n>max(3,2e-5*runs)]
c=r[~np.isin(r["dram"],hot)]
print("runs",runs,"pairs",len(r),"cold pairs",len(c),"distinct cold addresses",len(np.unique(c["dram"])))
k=np.unique(np.stack([c["base"].astype(np.int64),c["dram"].astype(np.int64)]),axis=1).shape[1]; print("distinct (task, address)",k)
print("runs that own a cold write",len(np.unique(c["run"])))
per=collections.Counter(c["base"].tolist()); tot=0
print("tasks",len(B),"with any cold write",len(per))
for b,x in per.most_common(16): tot+=x; print("  ",B[b][0],"cold",x,"runs",B[b][1],"per run %.4f"%(x/B[b][1]),"cumulative share %.2f"%(tot/len(c)))
print("lengths of cold writes",collections.Counter(c["length"].tolist()).most_common(12))
z=c[(c["dram"]&0xFFFF>=0x1000)&(c["dram"]&0xFFFF<0xF000)]; print("lengths, low half 1000-efff",collections.Counter(z["length"].tolist()).most_common(8))
don=collections.Counter(c["donor"].tolist()); print("donors used",len(don),"top 10 donor share %.2f"%(sum(x for _,x in don.most_common(10))/len(c)))
# length-aware slots. dead words from runs/tol/bisect.txt: 32d598, 32ddd8, 32ddf8; 32d584 (gResetTimer) from H-0006
def ok(s,L,need,bad): return any(s<=x<s+L for x in need) and not any(s<x+4 and x<s+L for x in bad)
T={"debug byte":((0x32D58C,),(0x32D584,0x32D598),0x32D500,0x32D600),"save number":((0x32DDF4,),(0x32DDD8,0x32DDF8),0x32DD80,0x32DE00),"save flags word":((0x207708,),(),0x207600,0x207720)}
L,nl=np.unique(c["length"],return_counts=True)
bank=np.bincount(c["dram"]>>16,minlength=64)
for nm,(need,bad,lo,hi) in T.items():
    s_eff=sum(nl[i]/len(c)*sum(ok(s,int(L[i]),need,bad) for s in range(lo,hi,8)) for i in range(len(L)))
    s_any=sum(nl[i]/len(c)*sum(ok(s,int(L[i]),need,()) for s in range(lo,hi,8)) for i in range(len(L)))
    l=need[0]&0xFFFF; h=c["dram"]&0xFFFF; m=(np.abs(h.astype(int)-l)<0x800).sum(); k=lo>>16; pb=bank[max(k-4,1):k+5].mean()/len(c)
    f=lambda s: -np.log2(m/512*s*pb/runs) if s else float("inf")
    print(f"{nm}: usable slots {s_eff:.3f}, ignoring the deadly neighbours {s_any:.3f} -> {f(s_eff):.1f} / {f(s_any):.1f} bits per run")
# does bank x low half predict joint counts? random 8-slot windows
rng=np.random.default_rng(1); h=c["dram"]&0xFFFF; e=o=0; J=collections.Counter((c["dram"]>>11).tolist()); lh=np.bincount(h>>11,minlength=32); 
X=[(J.get(b<<5|w,0), bank[b]*lh[w]/len(c)) for b in range(1,64) for w in range(2,30)]
X=np.array(X,float); print("bank x low half, windows of 0x800: sum observed %d expected %.0f, chi2/df %.2f, share of windows empty observed %.2f expected %.2f"%(X[:,0].sum(),X[:,1].sum(),((X[:,0]-X[:,1])**2/X[:,1].clip(.01)).mean(),(X[:,0]==0).mean(),np.exp(-X[:,1]).mean()))

fl=c["flags"]; print("cold writes from runs with a skipped vector instruction %.2f, all clean pairs %.2f"%(((fl&1)>0).mean(),((r["flags"]&1)>0).mean()))
s=np.array([B[b][0].startswith("S") for b in range(105)]); 
m=(np.abs((c["dram"]&0xFFFF).astype(int)-0x7708)<0x800); print("cold writes with the low half within 0x800 of the save flags",m.sum(),"from",len(np.unique(c["base"][m])),"tasks; distinct (task,address)",len({(a,b) for a,b in zip(c["base"][m].tolist(),c["dram"][m].tolist())}))
bk=(c["dram"]>>16)==0x20; print("cold writes in bank 0x20",bk.sum(),"in 0x206f00-0x207f00",((c["dram"]>=0x206F00)&(c["dram"]<0x207F00)).sum())
