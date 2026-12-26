"""S-18 test 10: what a mid-RESAMPLE entry really does (register trace).  python scripts/sv_t10.py <entry hex> <how many>"""
import collections, glob, sys, zlib
from sv_lib import *
from sv_t4 import ev
def tracer():
    import rsp_vk
    d = C.CDLL(str(ROOT / "external/sv/sv_trace.dll")); return d
def pod(k):
    for q in (CS, D):
        if (q / "jstates" / f"{k}.z").exists(): return zlib.decompress((q / "jstates" / f"{k}.z").read_bytes())
def trace(d, k, fb, end, pcs, mx=3000, limit=30000):
    o, i = (C.c_uint32 * (181 * mx))(), (C.c_uint32 * 3)(); n = d.tr_run(pod(k), fb, C.c_uint32(end), limit, arr(pcs), len(pcs), o, mx, i); return np.frombuffer(o, "<u4").reshape(-1, 181)[:n].copy(), list(i)
def vec(r, i): w = r[33 + 4 * i:37 + 4 * i]; return [int(x) - (int(x) >> 15 << 16) for q in w for x in (q >> 16, q & 0xFFFF)]
if __name__ == "__main__":
    en, many = int(sys.argv[1], 16), int(sys.argv[2]); E = evaluator(); T = tracer(); S, X, J = cmsounds(); A = [k for k, _ in S.most_common(8)]; ids = {state(E, k): k for k in A}
    fbs = [fb for _, fb in strips(sorted(glob.glob(str(ROOT / "runs/ss/strips.13*.jsonl"))), 900)]; r, _ = ev(E, list(ids), fbs, sorted(e for e, _ in X.most_common(30)), 6, 0x300000, 0x380000); r = r[(r[:, 8] == en) & (r[:, 4] == 32) & (r[:, 5] == 0)]
    print("events", len(r)); r = r[np.random.RandomState(4).permutation(len(r))[:many]]
    for x in r:
        k, fb, e = ids[int(x[0])], fbs[x[1]], int(x[2]); R0 = e + 0x1fd808 - 0x3B5000; px = lambda o: fb[R0 + o:R0 + o + 2].hex(); t, info = trace(T, k, fb, e, [en, 0x9d8, 0xad8, 0xb1c, 0x118]); print("==", k[:4], hex(e), "write", hex(x[3]), [f"{v:08x}" for v in x[9:17]], "cmd", px(0), px(2), px(4), px(6), "stop", info, "visits", collections.Counter(hex(v) for v in t[:, 0].tolist()))
        L_ = [q for q in t if q[0] == 0x9d8]
        for z in [0, 1, 2, 3, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, len(L_) - 2, len(L_) - 1]:
            if z < len(L_): q = L_[z]; print("  it", z, "r17.. %x %x %x %x | tab %x %x %x %x r18 %x r19 %x" % tuple(int(q[1 + g]) & 0xFFFF for g in (17, 13, 16, 12, 9, 5, 8, 4, 18, 19)), "v4", vec(q, 4), "v23.7", vec(q, 23)[7], "v22", vec(q, 22)[7])
        q = t[-1] if len(t) else None
        if z is not None and len(L_): q = L_[-1]; print("  v18", vec(q, 18), "v31", vec(q, 31), "v30", vec(q, 30), "v29", vec(q, 29), "v28", vec(q, 28), "v25", vec(q, 25))
