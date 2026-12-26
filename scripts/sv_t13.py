"""S-18 test 13: is the 'pixel sum' address (closed form, no RSP model) right? Places of the S-19 guides (read only) and stored pictures of the cs movement kind, against the model.  python scripts/sv_t13.py <pictures>"""
import collections, glob, json, random, sys, time, zlib
from sv_lib import *
from sv_t4 import ev
ENDS = np.arange(0x1D1A90, 0x1D23D0, 8); I0 = (ENDS + 0x1fd808 - 0x3B5000) // 2
def famrows(fam="-4_2236_8_5960_-3410000.0"):
    r = {}
    for g in glob.glob(str(ROOT / "runs/fast/pics.*.jsonl")):
        for l in open(g):
            if fam in l and l.endswith("\n"): q = json.loads(l); r.setdefault(q["pic"], (g, q))
    return list(r.values())
def famfb(g, q):
    with open(g.replace(".jsonl", ".bin"), "rb") as f: f.seek(q["off"]); return zlib.decompress(f.read(q["len"]))
def closed(fb):
    """per list end: handler, address, count pixel, output pixel"""
    P = np.frombuffer(fb, ">u2").astype(np.int64); w0, p4, p6 = P[I0], P[I0 + 2], P[I0 + 3]; o = ((0xfa0 + 4 * (p4 >> 8)) & 0xfff) >> 1
    return P[I0 + (0xc90 >> 1) + (w0 >> 8 & 127)] & 0xffc, ((p4 << 16 | p6) + (P[I0 + o] << 16 | P[I0 + o + 1])) & 0xffffff, P[I0 + 0x7f2], P[I0 + 0x7f1], w0
if __name__ == "__main__":
    E = evaluator(); S, X, J = cmsounds(); ks = [S.most_common(12)[i][0] for i in range(12)]; ids = {state(E, k): k for k in ks}
    for g in glob.glob(str(ROOT / "runs/sr/places.*.jsonl")):
        done = set()
        for l in open(g):
            if not l.endswith("\n"): continue
            j = json.loads(l)
            if j["pic"] in done: continue
            done.add(j["pic"]); fb = zlib.decompress(bytes.fromhex(j["fb"])); h, A, c, o, w = closed(fb); e = int(j["hits"][0][0], 16); k = (e - 0x1D1A90) // 8; r, _ = ev(E, list(ids), [fb], [e], 1, 0x300000, 0x380000); print(j["pic"], hex(e), "handler %x sum %x count %x out %x w0 %x" % tuple(int(v[k]) for v in (h, A, c, o, w)), "model entries", collections.Counter((hex(x[8]), hex(x[3]), x[4], f"{x[10]:08x} {x[12]:08x} {x[14]:08x}") for x in r.tolist()).most_common(4))
    rows = famrows(); random.Random(1).shuffle(rows); rows = rows[:int(sys.argv[1])]; fbs = [famfb(*q) for q in rows]; print("pictures", len(fbs)); r, n = ev(E, list(ids)[:2], fbs, ENDS.tolist(), 5, 0x200000, 0x3FFFFF); c = collections.Counter(); ex = collections.Counter(); CL = [closed(f) for f in fbs]
    for x in r.tolist():
        k = (x[2] - 0x1D1A90) // 8; h, A, cn, o, w = CL[x[1]]; same = int(A[k]) & ~7 == x[3]; c[hex(x[8]), "sum = address" if same else "other"] += 1
        if same: ex["count<0" if cn[k] >= 0x8000 else "count>0", x[4], x[5]] += 1
    print("events", len(r), "evals", n); print(c.most_common(40)); print(ex.most_common(20)); m = collections.Counter(); hit = {(x[1], x[2]) for x in r.tolist()}
    for i, (h, A, cn, o, w) in enumerate(CL):
        for k in np.nonzero((h >= 0x87c) & (h <= 0x890) & (A >= 0x200000) & (A < 0x3f0000))[0]: m[hex(int(h[k])), "count<0" if cn[k] >= 0x8000 else "count>0", "write" if (i, int(ENDS[k])) in hit else "none", "alpha/init %d copy %d" % (w[k] & 1, w[k] >> 1 & 1)] += 1
    print(sorted(m.items()))
