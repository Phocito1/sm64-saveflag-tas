"""S-10, RESEARCH ONLY (forced writes, L2): real 32-byte blocks of the pool (runs/bs/pool.json) over the test in initiate_delayed_warp. Success = stage select is up and the game runs on.
    python scripts/bs_tol.py <n per start> <address,address,...> <bytes> <log> [last vi 5290]"""
import os, json, pickle, sys, collections
from bs_lib import *
n64.DLL = ROOT / "external/n64headless/libn64.dll"
O = ROOT / "runs/bs"; n, AD, ln = int(sys.argv[1]), [int(x, 16) for x in sys.argv[2].split(",")], int(sys.argv[3])
last = int(sys.argv[5]) if len(sys.argv) > 5 else 5290
pool = [bytes.fromhex(x) for x in json.load(open(O / ("pool8.json" if ln == 8 else os.environ.get("BS_POOL", "pool.json"))))]
s, e = pickle.load(open(O / "v3_5040.pkl", "rb"))
m = N64(); m.load(s); m.movie(e)
while m.vi < 5110: m.frame()
st, out, tot = m.save(), open(O / sys.argv[4], "a"), collections.defaultdict(collections.Counter)
for a in AD:
    for i in range(n):
        d = pool[(i + AD.index(a) * n) % len(pool)][:ln]
        m.load(st); m.movie(e); force(m, a, d)
        sel, t, since, cr, sp, lv = None, m.u32(T), m.vi, 0, 0, []
        while m.vi < last and m.vi - since < 45:
            m.frame(2); x = m.u32(T)
            if x != t: t, since = x, m.vi
            if m.s16(sym("gCurrSaveFileNum")) == 4: sel = sel or m.vi
            cr = cr or m.u32(CR); q = m.u16(0x8033B250); sp = q or sp
            if m.s16(LV) not in lv: lv.append(m.s16(LV))
        alive = m.vi - since < 45
        k = "STAGE SELECT" if sel and alive else "credits/ending" if alive and (cr or sp == 0xFFFF) else "other special" if alive and sp else ("alive " + str(lv[-1]) if alive else "stops")
        tot[hex(a)][k] += 1
        out.write(json.dumps(dict(a=hex(a), data=d.hex(), kind=k, sel=sel, levels=lv, sp=hex(sp), cr=hex(cr))) + "\n"); out.flush()
    print(hex(a), ln, dict(tot[hex(a)]), flush=True)


