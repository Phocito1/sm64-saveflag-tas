"""S-01 step 0: which late inputs give new pictures cheaply, and what do derails do after the first task? SEARCH ONLY (save states, L2).
    python scripts/fast_probe.py <seconds> <seed> <out jsonl>"""
import collections, hashlib, json, random, sys, time
import fast_lib as L
from n64 import CL, CR, CD, CU, A, B

secs, seed, out = float(sys.argv[1]), int(sys.argv[2]), open(sys.argv[3], "a")
w = L.World(); g, rng, t0 = w.g, random.Random(seed), time.time()
F, R = L.F, L.R
tab = collections.defaultdict(collections.Counter)
while time.time() - t0 < secs:
    c = list(F.plans(rng, rng.choice((2228, 2230, 2232, 2234, 2236))))
    if not c: continue
    pl = rng.choice(c); r0 = rng.randint(2193, 2225)
    try:
        g.prefix(pl, r0); tail = g.branch(pl, 0 if pl["xs"][1] <= -79900 else 1)
    except RuntimeError: tail = None
    if tail is None: continue
    base = w.play(None, tail)
    if base is None: continue
    n = len(tail)
    st = w.state_at(tail, n - 12)
    seen = {}
    for fam in ["base"] + ["CL", "CR", "Roff", "stick", "CLe", "B", "Roff2"] * 2:
        t = [int(x, 16) for x in tail]
        if fam in ("CL", "CR"): t[rng.randint(n - 9, n - 3)] |= {"CL": CL, "CR": CR}[fam] << 16
        if fam == "CLe": t[rng.randint(n - 12, n - 9)] |= rng.choice((CL, CR)) << 16
        if fam == "Roff": t[rng.randint(n - 9, n - 3)] &= ~R
        if fam == "Roff2":
            k = rng.randint(n - 9, n - 4)
            for q in range(k, k + rng.randint(2, 4)): t[min(q, n - 1)] &= ~R
        if fam == "stick":
            v = rng.choice((0x5000, 0xB000, 0x0050, 0x00B0)); k = rng.randint(n - 9, n - 4)
            for q in range(k, n): t[q] = t[q] & ~0xFFFF | v
        if fam == "B": t[rng.randint(n - 7, n - 3)] ^= B << 16
        a = w.play(st, [f"{v:08x}" for v in t])
        T = tab[fam]; T["runs"] += 1
        if a is None: continue
        T["derail"] += 1; T["alive"] += a["alive"]; T["new pic"] += a["pic"] not in seen; T["new end"] += a["end"] not in {v for v in seen.values()}; seen.setdefault(a["pic"], a["end"])
        a.pop("fb"); a["snap"] = None
        out.write(json.dumps(dict(fam=fam, p=pl["p"], xs=pl["xs"], n=n, **a)) + "\n"); out.flush()
print("seconds", round(time.time() - t0), "plays", w.n)
for k, v in tab.items(): print(k, dict(v))
