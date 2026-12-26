"""S-12: neighbours of a hit that already works in several settings: is there one that hits in ALL five? SEARCH ONLY (states, L2; no RAM write). Good ones go to rf_check.py from power-on.
    RF_HEAD=2.6 python scripts/rf_near.py <seconds> <seed> <hits file> <line>
Same camera (same picture), other late C-down patterns, a C-up while R holds the camera, other movement plans of the same kind. One plain console per setting (own copy of the library each), in the order rr, ri, ii8, ii, ir;
a variant is dropped at the first setting whose (list end, RSP state) does not hit by the offline model.  -> runs/rf/near.<seed>.jsonl"""
import collections, glob, json, os, random, shutil, sys, time, zlib
os.environ.setdefault("FAST_BLOCKS", "500")
import rf_lib as F
from rf_lib import L, D, n64, CD, CU
from fast_plans import first
secs, seed, src, line = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3], int(sys.argv[4])
t0, rng, n, E = time.time(), random.Random(seed), collections.Counter(), L.Eval()
E.ev.add(*L.P_first())
hit = json.loads(open(src).read().splitlines()[line]); T0 = F.tail(hit["tail"]); pl0 = hit["plan"]["plan"]; r0, cam = hit["plan"]["r0"], {int(k): v for k, v in hit["plan"]["cam"].items()}
FB = {}
for g in glob.glob(str(D / "cams.*.jsonl")):
    for l in open(g):
        if l[9:17] in (hit["pic"], hit["want"]) and l.endswith("\n"): FB[l[9:17]] = zlib.decompress(bytes.fromhex(json.loads(l)["fb"]))
fam = lambda q: "_".join(map(str, (first(q)[1], q["p"], q["yaw1"], q["yaw2"], round(q["v"], -4))))
PL = [q for p in glob.glob("runs/fast/plans.*.jsonl") for l in open(p) for q in json.loads(l)["plans"] if fam(q) == fam(pl0)]
print("pictures", list(FB), "plans", len(PL), flush=True)
dd = D / "dll"; dd.mkdir(exist_ok=True)
SETS, W = os.environ.get("RF_ORDER", "rr,ri,ii8,ii,ir").split(","), {}


def own(s, f):
    q = dd / f"{seed}_{s}.dll"
    if not q.exists(): shutil.copy(f, q)
    return q


class Mover(L.World):
    def __init__(self):
        n64.DLL = own("mv", n64.ROOT / "external/ac/plain_rr.dll"); self.g = L.Gen(); self.plain, self.m, self.n = self.g.t.m, None, 0


mv, plain = Mover(), F.PLAIN
for s in SETS:
    F.PLAIN = own(s, plain); W[s] = F.World(s)
print("ready", round(time.time() - t0), flush=True)
out = open(D / f"near.{seed}.jsonl", "a"); seen, ends = {}, {s: collections.Counter() for s in SETS}


def can(i, k):
    if k not in seen:
        seen[k] = {(p, h[2]): (f"{h[7]:08x}", L.stars(h[5:])[1]) for p in FB for h in L.cells(E, [i], [FB[p]], list(range(0x1D1D00, 0x1D2100, 8)), 2)}
    return seen[k]


def variant():
    if rng.random() < .5 and PL:
        pl = dict(rng.choice(PL)); pl["signs"] = {int(k): v for k, v in pl["signs"].items()}; total, js = len(pl["early"]) + pl["late"], L.F.jumps(pl["p"])
        free = [x + 1 for x in js[:-1] if x + 1 != 2222]; k = rng.randint(max(0, total - 7), min(total, 4, len(free)))
        pl["early"], pl["late"] = sorted(rng.sample(free, k)), total - k
        x = mv.make(pl, r0, 0 if pl["xs"][1] <= -79900 else 1, cam)
        if not x: n["missed"] += 1; return None
        t = F.tail(x[0]); n["other movement"] += 1
    else: t = list(T0); n["same movement"] += 1
    ln = len(t)
    if rng.random() < .6: t[rng.randint(r0 - 2190 + 2, 51)] |= CU << 16
    for q in range(ln - 13, ln - 7): t[q] &= ~(CD << 16)
    q = ln - 13 + rng.randint(0, 4)
    while q < ln - 7:
        if rng.random() < .6: t[q] |= CD << 16; q += 2
        else: q += 1
    return t


say, old = 0, set()
while time.time() - t0 < secs:
    if time.time() - say > 60: say = time.time(); print(round(say - t0), dict(n), {s: [(hex(e)[-4:], c) for e, c in v.most_common(5)] for s, v in ends.items()}, flush=True)
    t = variant()
    if not t or tuple(t) in old: continue
    old.add(tuple(t)); r = {}
    for s in SETS:
        a = W[s].sound(W[s].base, t); n[s] += 1
        if not a or not a[0]: ends[s][0] += 1; break
        ends[s][a[0]] += 1; i, k = E.add(a[1])
        if i < 0: break
        c = [v for (p, e), v in can(i, k).items() if e == a[0]]; E.d.fe_drop(i); r[s] = [hex(a[0]), k[:4], c[:2]]
        if not c: break
        n[s + " ok"] += 1
    if sum(bool(v[2]) for v in r.values()) >= 2 or len(r) > 2:
        out.write(json.dumps(dict(ok=[s for s in r if r[s][2]], r=r, want=hit["want"], pic=hit["pic"], flags=hit["flags"], stars=hit["stars"], tail=[f"{v:08x}" for v in t])) + "\n"); out.flush(); print("NEAR", r, flush=True)
print("RESULT", dict(n), flush=True)
