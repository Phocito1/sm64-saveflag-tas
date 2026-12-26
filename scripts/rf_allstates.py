"""S-12, offline (L1/L2): the fast pictures (cams.*.jsonl except the 64-star ones) with every RSP state seen in ANY setting, all list ends. Which state can write fast flags?  python scripts/rf_allstates.py"""
import collections, glob, json, os, time, zlib
os.environ["FAST_BLOCKS"] = "500"
import fast_lib as L
D = L.P.ROOT / "runs/rf"; E = L.Eval(); E.ev.add(*L.P_first()); t0 = time.time()
ids = {}
for g in sorted(glob.glob(str(D / "jstates/*.z"))): ids[os.path.basename(g)[:-2]] = E.load(open(g, "rb").read())
name = {i: q for q, i in ids.items()}; FB = {}
for g in glob.glob(str(D / "cams.*.jsonl")):
    if g.endswith("cams.500.jsonl"): continue
    for l in open(g):
        if l.endswith("\n") and l[9:17] not in FB: FB[l[9:17]] = zlib.decompress(bytes.fromhex(json.loads(l)["fb"]))
print("states", len(ids), "pictures", len(FB), flush=True)
P = list(FB); c = collections.defaultdict(set); k = collections.defaultdict(set)
for h in L.cells(E, list(ids.values()), [FB[p] for p in P], list(range(0x1D1C00, 0x1D20E0, 8)), 4):
    fl, s = h[7], L.stars(h[5:])[1]; k[name[h[0]][:4]].add(P[h[1]])
    if fl & 0xA0 and fl & 0x200 and s < 50: c[name[h[0]][:4], hex(h[2])[-4:]].add(P[h[1]])
print("fast", {a: len(b) for a, b in sorted(c.items())}); print("any key", {a: len(b) for a, b in sorted(k.items())}); print(round(time.time() - t0), "s")
