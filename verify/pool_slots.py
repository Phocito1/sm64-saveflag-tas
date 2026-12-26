"""Review of N-05: what the N-01 forced tests (RDRAM writes through the uncached alias, L2) say for each pool start slot and write length. Reads only."""
import json, collections, glob
C=collections.defaultdict(list)
for f in ("runs/tol/fine_vcutm.jsonl","runs/tol/dense_bss.0.jsonl"):
    rng=collections.Counter(); n=0
    for l in open(f):
        r=json.loads(l)
        if r.get("control"): print("control",f,r.get("tags"),r.get("path"),r.get("same")); continue
        n+=1; rng[r["a"]>>8]+=1; C[r["a"],r["n"]].append(r)
    print(f,n,"ranges",sorted(hex(x<<8) for x in rng)[:60])
for nm,lo,hi in (("debug",0x32D560,0x32D5A0),("save",0x2076E8,0x207720),("savenum",0x32DDC8,0x32DE00)):
    for n in (8,0x20,0x50):
        for a in range(lo,hi,8):
            q=C.get((a,n))
            if q: print(nm,"%06x"%a,"len %02x"%n,"trials",len(q),"dead",sum(x["dead"] for x in q),"tags",dict(collections.Counter(t for x in q for t in x["tags"])),"file",sorted({x["file"] for x in q})[:4])
