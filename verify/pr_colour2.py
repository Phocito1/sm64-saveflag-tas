"""Fast pictures only: colours in the lines the long read can reach (DMEM row = 4096 bytes from end + 0x1FD808), for D578 / D580 / D588. Where are they?"""
import glob,json,zlib,collections
import numpy as np
FB=0x3B5000; lo_=(0x1D1A00+0x1FD808-FB)//640; hi_=(0x1D58F8+0x1FD808+4096-FB)//640+1; print("lines read by the scanned ends",lo_,hi_)
H=np.zeros(65536,np.int64); S=[]; shapes=collections.Counter()
for p in sorted(glob.glob("runs/fast/pics.*.jsonl")):
    b=open(p.replace(".jsonl",".bin"),"rb")
    for l in open(p):
        if not l.endswith("\n"): continue
        q=json.loads(l); b.seek(q["off"]); s=zlib.decompress(b.read(q["len"])); shapes[len(s),q["fam"]]+=1
        r=np.frombuffer(s,">u2").reshape(-1,320)[lo_:hi_]; h=np.bincount(r.ravel(),minlength=65536); H+=h; S.append((q["pic"],q["fam"],np.nonzero(h)[0].astype(np.uint16)))
print(shapes.most_common(8)); nz=np.nonzero(H)[0]; tot=float(H.sum()); rgb=lambda v:(v>>11,v>>6&31,v>>1&31,v&1); print("pictures",len(S),"colours",len(nz))
for lo in (0xD578,0xD580,0xD588):
    P=[]; pr=0.0
    for v in range(lo,lo+8):
        o=(v-nz)&0xFFFF; g=H[o]>0; P+=[(int(min(H[a],H[c])),int(a),int(c)) for a,c in zip(nz[g],o[g])]; pr+=float((H[nz[g]].astype(float)*H[o[g]]).sum())/tot**2
    P.sort(reverse=True); print(hex(lo),"pairs",len(P),"chance %.2e"%pr,[(n,rgb(a),rgb(c)) for n,a,c in P[:4]])
    k=collections.Counter()
    for pic,fam,z in S:
        m=np.zeros(65536,bool); m[z]=True
        if any(m[(v-z.astype(np.int64))&0xFFFF].any() for v in range(lo,lo+8)): k[fam]+=1
    print("   pictures that hold both colours themselves:",sum(k.values()),k.most_common(5))
