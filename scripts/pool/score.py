"""Score recorded writes (pool.cpp .rec files) against target slots.   python scripts/pool/score.py <prefix> ..."""
import re, sys, numpy as np
DT = np.dtype([("run", "<u4"), ("base", "<u2"), ("donor", "<u2"), ("dram", "<u4"), ("sp", "<u4"), ("length", "<u2"), ("count", "<u2"), ("skip", "<u2"), ("flags", "<u2"), ("data", "u1", 24)])
rec, runs, clean, base = [], 0, 0, {}
for i, p in enumerate(sys.argv[1:]):
    r = np.fromfile(p + ".rec", DT); r["run"] += i << 26; rec.append(r)
    for l in open(p + ".txt"):
        if l.startswith("RUNS"): print(l.strip()[:420]); runs += int(l.split()[1]); clean += int(re.search(r"clean (\d+)", l)[1])
        if l.startswith("BASE"):
            q = l.split(); b = base.setdefault(q[2], [0, 0, 0]); b[0] += int(q[4]); b[1] += int(q[6]); b[2] += int(q[8])
r = np.concatenate(rec); n = len(r)
key = (r["run"].astype(np.uint64) << np.uint64(22)) | r["dram"].astype(np.uint64); u = np.unique(key, return_index=True)[1]; r = r[u]
print("runs", runs, "clean", clean, "records", n, "distinct run-address pairs", len(r), "distinct addresses", len(np.unique(r["dram"])))
one = r[r["count"] == 1]
print("single rows", len(one), "lengths", dict(zip(*map(lambda x: x.tolist(), np.unique(one["length"], return_counts=True)))))
nz = one["data"].any(axis=1)
print("data all zero in the first 24 bytes: %.1f%%" % (100 * (1 - nz.mean())))
v, k = np.unique(r["dram"], return_counts=True); o = np.argsort(-k)[:24]
print("top addresses", [(hex(v[i]), int(k[i])) for i in o])
sh = np.bincount(r["dram"] >> 16, minlength=64); print("pairs per 64 KB", " ".join(f"{i:02x}:{c}" for i, c in enumerate(sh)))
hi = r[(r["dram"] >= 0x8000)]
print("pairs at 0x8000 and up", len(hi), "distinct", len(np.unique(hi["dram"])), "same low 16 bits as high:", int(((hi["dram"] >> 8 & 0xFF00) == (hi["dram"] & 0xFF00)).sum()))
def bits(x): return "none" if x <= 0 else "%.1f bits" % -np.log2(x)
T = [("debug select byte, start 32D570-32D588", 0x32D570, 0x32D588), ("save flags/stars, start 2076F0-207718", 0x2076F0, 0x207718), ("save number, start 32DDD8-32DDF0", 0x32DDD8, 0x32DDF0),
     ("credits block, start 33B250", 0x33B250, 0x33B250), ("script word, start 0FA3B0-0FA3C8", 0x0FA3B0, 0x0FA3C8)]
w = 0x10000
tot = 0
for name, a, b in T:
    slots = (b - a) // 8 + 1
    d = r["dram"]; hit = int(((d >= a) & (d <= b)).sum())
    res = []
    for ww in (0x4000, 0x10000, 0x40000):
        m = r[(d >= a - ww) & (d < a + ww)]; dn = len(np.unique(m["dram"]))
        dens = len(m) / (2 * ww / 8) / runs * slots                                 # every pair counts
        dens1 = dn / (2 * ww / 8) / runs * slots                                     # every address counts once: removes hot spots
        res.append(f"+-{ww:x}: {bits(dens)} / {bits(dens1)}")
    print(f"{name}: slots {slots} direct hits {hit} smoothed per run (pairs / distinct)", "; ".join(res))
for k, (x, c, h) in sorted(base.items(), key=lambda q: -q[1][2] / max(1, q[1][0]))[:80]:
    print(f"  base {k} runs {x} clean {c / x:.3f} writing {h / x:.4f}")
np.save("runs/pool/last.npy", r)
