"""S-17, offline (L1/L2): known key pictures (S-12 cams.*, multi.*) x every RSP state seen in con12 / con28 x all list ends.  python scripts/cs_can.py <threads>  -> runs/cs/can.json {pic: {state: {end: [flags, stars]}}}"""
import collections, glob, json, os, sys, time, zlib
os.environ["FAST_BLOCKS"] = "500"
import fast_lib as L
from cs_lib import D, done
E = L.Eval(); E.ev.add(*L.P_first()); t0 = time.time()
use = collections.Counter((v["st"], s) for g in glob.glob(str(D / "agree.*.jsonl")) for r in done(g) for s, v in r.items() if isinstance(v, dict) and v.get("st"))
ids = {E.load((D / "jstates" / f"{k}.z").read_bytes()): k for k in {k for k, _ in use}}
FB, root = {}, {}
for g in glob.glob("runs/rf/cams.*.jsonl") + glob.glob("runs/rf/multi.*.jsonl"):
    for l in open(g):
        if l.endswith("\n") and l[9:17] not in FB:
            j = json.loads(l); FB[j["pic"]] = zlib.decompress(bytes.fromhex(j["fb"])); root[j["pic"]] = j.get("root", j["pic"])
P = list(FB); out = collections.defaultdict(lambda: collections.defaultdict(dict)); print("states", len(ids), "pictures", len(P), use.most_common(12), flush=True)
ends = list(range(0x1D1C00, 0x1D2100, 8))
for i in range(0, len(P), 16):
    for h in L.cells(E, list(ids), [FB[p] for p in P[i:i + 16]], ends, int(sys.argv[1]), most=20000):
        out[P[i + h[1]]][ids[h[0]]][hex(h[2])[-4:]] = [f"{h[7]:08x}", L.stars(h[5:])[1]]
json.dump(dict(root=root, can=out), open(D / "can.json", "w"))
fast = lambda f: int(f[0], 16) & 0xA0 and int(f[0], 16) & 0x200 and f[1] < 50
c = collections.defaultdict(set); g = collections.defaultdict(set)
for p, a in out.items():
    for k, es in a.items():
        for e, f in es.items(): (c if fast(f) else g)[k, e].add(p)
print("FAST"); [print(k[0][:6], k[1], len(v), sorted(v)[:4]) for k, v in sorted(c.items())]
print("64"); [print(k[0][:6], k[1], len(v), sorted(v)[:3]) for k, v in sorted(g.items()) if len(v) > 1]
print(round(time.time() - t0), "s")