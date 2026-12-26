import glob,collections,struct
from rsp_lib import RUNS
seen=set(); n=0; C=collections.Counter()
for p in glob.glob(str(RUNS / "*_rdram.bin")) + glob.glob(str(RUNS / "imm_caps/*.ram")):
    r=open(p,"rb").read()
    for fb in (0x38F800,0x3B5000,0x3DA800):
        b=r[fb:fb+0x25800]
        if b in seen: continue
        seen.add(b); px=struct.unpack(">76800H",b); n+=len(px)
        C["b251-b257"]+=sum(1 for v in px if 0xB250<=v<=0xB257); C["low byte 33"]+=sum(1 for v in px if v&255==0x33); C["0017 or 0015"]+=sum(1 for v in px if v in(0x17,0x15)); C["ffff"]+=px.count(0xffff); C["13xx"]+=sum(1 for v in px if v>>8==0x13)
        C["pair for 33b250"]+=sum(1 for i in range(0,len(px)-1,2) if px[i]&255==0x33 and 0xB250<=px[i+1]<=0xB257)
print("exact pictures",len(seen),"pixels",n,dict(C))
