import collections, sys
import xh_lib as H
from xh_lib import L, D
E=L.Eval(); E.ev.add(*L.P_first())
C=L.C
R=[];V=[];A=[]
for p in sorted((D/"jstates").glob("*.z")):
    i=E.load(p.read_bytes()); a,v,ac=(C.c_uint32*32)(),(C.c_int16*256)(),(C.c_int64*8)()
    E.d.pe_regs(i,a,v); E.d.pe_acc(i,ac); e=E.ev.info(i)[0]; a=list(a); a[2]=(a[2]-e)&0xffffffff; a[28]=(a[28]-e)&0xffffffff
    R.append((p.stem[:5],e,a)); V.append(list(v)); A.append(list(ac))
print(len(R))
for k in range(32):
    c=collections.Counter(r[2][k] for r in R)
    if len(c)>1: print("r%d"%k,len(c),[(hex(a),b) for a,b in c.most_common(5)])
for k in range(32):
    c=collections.Counter(tuple(v[8*k:8*k+8]) for v in V)
    if len(c)>1: print("v%d"%k,len(c),c.most_common(3))
print("acc",len(collections.Counter(map(tuple,A))))
import json
