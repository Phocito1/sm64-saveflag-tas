"""S-14: free phase sweep with the exact buffer model. Phase = where the sound clock stands against the picture clock when the sound restarts after the level load (VI 4219). Unit: samples (31.2 us)."""
import collections, random, sys
sys.path.insert(0,"scripts"); from co_phase import load, model, T
r,C,W=load("runs/co/trace_rf3.json")
i0=[i for i,x in enumerate(C) if x[3]==0 and x[0]<r["glitch"]][-1]+1
i1=max(i for i,x in enumerate(C) if x[0]<=r["glitch"])
shift=len([1 for x in W if x[1]<C[i0][1]]); hist=[W[shift][2],W[shift+1][2]]; tot0=C[i0][4]; P=5858.0
t=[x[1]-C[i0][1] for x in C[i0:i1+1]]                       # recorded read times (clocks)
grid=[(x[0]-C[i0][0])*3134084.0 for x in C[i0:i1+1]]
def run(ph,period,jit=0,rnd=None,gain=1.0):
    c0=C[i0][2]
    Cs=[int(c0+ph+(g+(a-g)*gain+(rnd.uniform(-jit,jit)*187.5 if jit else 0))/period) for a,g in zip(t,grid)]
    return model(Cs,hist,tot0)
base=run(0.5,P); print("ares phase: tail",base[-8:],"sum",sum(base), "real",[w[2] for w in W[shift+2:shift+2+len(base)]]==base)
CON=187.5e6*1521/48681818
for name,per in (("ares clock",P),("console clock (video clock / 1521)",CON)):
    D=collections.OrderedDict()
    for k in range(0,64):
        m=run(k/4,per); D.setdefault((tuple(m[-6:])),[]).append(k/4)
    print(name,"period",round(per,3),":",len(D),"different last-6 patterns over one full turn of 16 samples")
    for a,b in D.items(): print("   ",a,"share",len(b)/64, "phases",b[0],"..",b[-1])
rnd=random.Random(1)
for jit in (1,3,10,30):
    q=collections.Counter(); s=collections.Counter()
    ref=run(5.3,CON)
    same6=same3=sames=0
    for ph in [x*0.8 for x in range(20)]:
        ref=run(ph,CON)
        for n in range(10):
            m=run(ph,CON,jit,rnd); same6+=m[-6:]==ref[-6:]; sames+=(sum(m)==sum(ref)); same3+=m[-60:]==ref[-60:]
    print("read jitter +-",jit,"us: same last 6",same6/200,"same last 60",same3/200,"same total",sames/200)
