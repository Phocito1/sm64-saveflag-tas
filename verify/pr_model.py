"""Skeptic check of track COPY sections 1, 3, 4, 6. Offline. Own pixel model in numpy (vectorised over pictures), own counts of their logs.
    python verify/pr_model.py"""
import collections, glob, json, os, pathlib, random, zlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; D = ROOT / "runs/pc"; FB = 0x3B5000
import sys; sys.path.insert(0, str(ROOT / "scripts"))


def model(strip, r0, E):
    """my own reading of audio.s: returns (target, source, length halfword) or None. DMEM[0x380 + i] = RDRAM[E + 0x1FD808 + i], wrapping"""
    o = E + 0x1FD808 - FB - 640 * r0
    if o < 0 or o + 4096 > len(strip): return "out"
    row = strip[o:o + 4096]; dm = row[0xC80:] + row[:0xC80]; W = lambda a: int.from_bytes(dm[a:a + 4], "big"); H = lambda a: int.from_bytes(dm[a:a + 2], "big")
    w0, w1 = W(0x380), W(0x384); pc = H(0x10 + (w0 >> 23 & 0xFE)) & 0xFFC
    if pc not in (0x250, 0x254): return None
    if H(0x364) == 0: return None
    return (W(0x320 + ((w1 >> 24) << 2)) + (w1 & 0xFFFFFF)) & 0xFFFFF8, H(0x362), H(0x364)


# 1. sample of ss strips: my model against their event list
names = json.load(open(D / "names.ss.json")); ev = np.load(D / "ev.ss.npy"); evf, evr = np.load(D / "ev.fast.npy"), np.load(D / "ev.rf.npy")
print("events", len(ev), len(evf), len(evr), "sum", len(ev) + len(evf) + len(evr), "pictures", len(names), len(json.load(open(D / "names.fast.json"))), len(json.load(open(D / "names.rf.json"))))
start = np.searchsorted(ev[:, 0], np.arange(len(names) + 1)) if (np.diff(ev[:, 0].astype(np.int64)) >= 0).all() else None
rng = random.Random(2026); idx = {}
for i, n in enumerate(names): idx[n[0]] = i
ENDS = list(range(0x1D1A00, 0x1D2600, 8)) + list(range(0x1D4F00, 0x1D5900, 8)); tot = bad = pics = 0; alls = []; colours = np.zeros(65536, np.int64); seen = 0
files = sorted(glob.glob(str(ROOT / "runs/ss/strips.*.jsonl"))); order = {}
for i in range(len(ev)) if False else []: pass
if start is None:
    o = np.argsort(ev[:, 0], kind="stable"); ev = ev[o]; start = np.searchsorted(ev[:, 0], np.arange(len(names) + 1))
usedseg = np.zeros(65536, np.int64); usedcmd = np.zeros(65536, np.int64)
for p in files:
    ls = open(p).read().split("\n")[:-1]; b = open(p.replace(".jsonl", ".bin"), "rb")
    for l in rng.sample(ls, min(len(ls), 40)):
        q = json.loads(l); b.seek(q[4])
        try: s = zlib.decompress(b.read(q[5]))
        except zlib.error: continue
        colours += np.bincount(np.frombuffer(s[:len(s) & ~1], ">u2"), minlength=65536); seen += 1
        i = idx.get(q[0])
        if i is None or names[i][1] != os.path.basename(p) or pics >= 1500: continue
        pics += 1; mine = {(E, *x) for E in ENDS for x in [model(s, 160, E)] if x and x != "out"}; their = {tuple(x) for x in ev[start[i]:start[i + 1], 1:5].tolist()}
        tot += len(their); bad += len(mine ^ their)
print("strips compared", pics, "their copies", tot, "different", bad)
# 2. their totals over the debug byte
for nm, e in (("ss", ev), ("fast", evf), ("rf", evr)): alls.append(e)
A = np.concatenate(alls); T, L = A[:, 2].astype(np.int64), A[:, 4].astype(np.int64); rows, k = ((L - 1) >> 12) + 1, ((L - 1) & 0xFF8) + 8; N = rows * k
w = (T <= 0x32D58C) & (T + N > 0x32D58C); print("cover the debug byte", int(w.sum()), "of", len(A), "smallest", sorted(collections.Counter(N[w].tolist()).items())[:5], "nearest starts", sorted(collections.Counter(T[w].tolist()).items())[-8:])
print("skip bits in the length halfword? (rows > 1 write with skip from bits 20+: none, halfword)", "one-row copies over it", int((w & (rows == 1)).sum()))
print("0x32D568 starts", [(int(x)) for x in N[w & (T == 0x32D568)]][:30])
near = (T >= 0x32D560) & (T <= 0x32D58F); print("any start 0x32D560..58F, all lengths", collections.Counter((hex(a), int(s >> 12 & 1)) for a, s in zip(T[near].tolist(), A[near][:, 3].tolist())))
# 3. colour sums with the full colour set of the sample, and with the pixels really used
nz = np.nonzero(colours)[0]; print("strips for colours", seen, "different colours", len(nz)); sset = np.zeros(65536, bool); sset[nz] = True
for lo in (0x8C40, 0xD568, 0xD570, 0xD578, 0xD580, 0xD588):
    pairs = []; pr = 0.0; tt = colours.sum()
    for v in range(lo, lo + 8):
        o = (v - nz) & 0xFFFF; ok = sset[o]; pr += float((colours[nz[ok]].astype(float) * colours[o[ok]]).sum()) / float(tt) ** 2; pairs += [(int(a), int(c)) for a, c in zip(nz[ok], o[ok])]
    rgb = lambda v: (v >> 11, v >> 6 & 31, v >> 1 & 31, v & 1); best = sorted(pairs, key=lambda x: -min(colours[x[0]], colours[x[1]]))[:3]
    print(hex(lo), "pairs of colours", len(pairs), "chance %.2e" % pr, [(rgb(a), rgb(c), int(colours[a]), int(colours[c])) for a, c in best])
lw = (T & 0xFFF8); print("events (all) with low half D568..D588", {hex(v): int((lw == v).sum()) for v in (0xD560, 0xD568, 0xD570, 0xD578, 0xD580, 0xD588, 0xD590)})
# 4. screening recount
R = {}
for g in sorted(glob.glob(str(D / "void24/code.*.jsonl"))) + sorted(glob.glob(str(D / "code.*.jsonl"))):
    v = "void24" in g; n = os.path.basename(g).split(".")[1]
    if n == "ctl": continue
    for l in open(g):
        try: j = json.loads(l)
        except ValueError: continue
        if v and j["out"] != "L18 stops": continue
        R[tuple(j["w"])] = (j["out"], v)
c = collections.Counter(("stops" if "stop" in o or "stuck" in o else o, v) for o, v in R.values()); print("screening", len(R), dict(c))
print("controls", *open(D / "code.ctl.0.jsonl").read().split("\n"), sep="\n   ")
for n in "ntuk": L_ = {tuple(x) for x in json.load(open(D / f"list.{n}.json"))}; print("list", n, len(L_), "tested", len(L_ & set(R)))
# 5. force logs recount
F = {}
for g in glob.glob(str(D / "force.*.jsonl")):
    for l in open(g):
        if l.endswith("\n"): j = json.loads(l); F[str((j["movie"], j["phase"], j["w"]))] = j
c = collections.defaultdict(collections.Counter)
for j in F.values():
    w = j["w"]
    if isinstance(w, list): n = (((w[2] - 1) >> 12) + 1) * (((w[2] - 1) & 0xFF8) + 8); key = (hex(w[0]), "long" if n > 256 else "short", "aud", j["aud"] if j["aud"] is None else bool(j["aud"]), "rst", j["rst"] if j["rst"] is None else bool(j["rst"]), "dbg", bool(j["dbg"]))
    else: key = (str(w),)
    c[key][("select " if j["select"] else "no select ") + ("alive" if j["alive"] else "stops")] += 1
for k_, v in sorted(c.items(), key=str): print("force", *k_, dict(v))

