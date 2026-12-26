"""S-09: more pictures near the two that hit with nearly every sound state (6859f5c9 at list end 0x1D1E20, a702f24a at 0x1D1E10). SEARCH ONLY (states, L2).
Small changes of their camera input (press polls, direction, first R poll); the picture is drawn in the recompiler build, which is faster and draws the same picture (S-03). Offline test at all list ends with the
common states of the interpreter build and of the recompiler build.     python scripts/ac_cams.py <seconds> <seed>      -> runs/ac/cams.<seed>.jsonl"""
import collections, glob, json, os, random, sys, time, hashlib
os.environ.setdefault("FAST_BLOCKS", "500")
import fast_lib as L
from fast_plans import first
from n64 import CL, CR
secs, seed = float(sys.argv[1]), int(sys.argv[2])
D, t0, rng, n = L.P.ROOT / "runs/ac", time.time(), random.Random(seed), collections.Counter()
FAM = "-4_2236_8_5960_-3410000.0"
E = L.Eval(); E.ev.add(*L.P_first())
SII = ["fb9e3bf135", "c67ed907c9", "487328e6a1", "b3ce130ef5"]
ids = {E.load((D / "jstates" / f"{k}.z").read_bytes()): "ii " + k[:4] for k in SII}
S = L.joint()[FAM][0]
for k in [k for k in sorted(S, key=S.get, reverse=True)][:4]:
    ids[E.load((L.P.ROOT / "runs/fast/jstates" / f"{k}.z").read_bytes())] = "rr " + k[:4]
ends = list(range(0x1D1D80, 0x1D2100, 8))
SRC = {}
for g in glob.glob("runs/fast/pics.*.jsonl"):
    for l in open(g):
        if l[9:17] in ("6859f5c9", "a702f24a"):
            q = json.loads(l); SRC[q["pic"]] = q
CAMS = [(q["r0"], {int(k): v for k, v in q["cam"].items()}, q["pic"]) for q in SRC.values()]
print("sources", [(c[2], c[0], c[1]) for c in CAMS], "states", list(ids.values()), flush=True)
PLANS = [q for p in glob.glob("runs/fast/plans.*.jsonl") for l in open(p) for q in json.loads(l)["plans"] if "_".join(map(str, (first(q)[1], q["p"], q["yaw1"], q["yaw2"], round(q["v"], -4)))) == FAM]
w, seen, done, pics, say = L.World(), set(), set(), {}, 0
while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time(); print(round(say - t0), dict(n), flush=True)
    for g in glob.glob(str(D / "cams.*.jsonl")):              # good cameras of all workers are new starting points
        for l in open(g):
            if l.endswith("\n") and l not in done:
                done.add(l); q = json.loads(l); CAMS.append((q["r0"], {int(k): v for k, v in q["cam"].items()}, q["pic"]))
    r0, cam, src = rng.choice(CAMS); cam = dict(cam)
    for _ in range(rng.choice((1, 1, 2, 3))):
        a, k = rng.random(), rng.choice(sorted(cam)) if cam else None
        if a < .55 and k is not None:
            v = cam.pop(k); cam[max(2192, k + rng.choice((-3, -2, -1, -1, 1, 1, 2, 3)))] = v
        elif a < .65 and k is not None: cam[k] = CL if cam[k] == CR else CR
        elif a < .75 and len(cam) > 1: cam.pop(k)
        elif a < .85: cam[rng.randint(2192, r0 - 1)] = rng.choice((CL, CR))
        else: r0 = min(2236, max(2212, r0 + rng.choice((-2, -1, 1, 2))))
    cam = {k: v for k, v in sorted(cam.items()) if k < r0}
    key = (r0, tuple(cam.items()))
    if key in seen: continue
    seen.add(key); n["cameras"] += 1
    pl = dict(rng.choice(PLANS)); pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
    x = w.make(pl, r0, 0 if pl["xs"][1] <= -79900 else 1, cam)
    if not x: n["missed"] += 1; continue
    a = w.play(x[1], x[0], cap=1)
    if not a: n["no derail"] += 1; continue
    n["pictures"] += a["pic"] not in pics; pics[a["pic"]] = 1
    hs = L.cells(E, list(ids), [a["fb"]], ends, 1)
    if hs:
        by = collections.defaultdict(list)
        for h in hs: by[hex(h[2])].append((ids[h[0]], f"{h[7]:08x}", L.stars(h[5:])[1], h[4]))
        n["PLACES"] += 1
        r = dict(pic=a["pic"], r0=r0, cam=cam, src=src, ends={e: v for e, v in by.items()}, plan=pl, kick=0 if pl["xs"][1] <= -79900 else 1, tail=x[0], rr_end=hex(a["end"]))
        open(D / f"cams.{seed}.jsonl", "a").write(json.dumps(r) + "\n")
        print("PLACE", a["pic"], r0, cam, {e: (len(v), v[0][1:]) for e, v in by.items()}, flush=True)
print("RESULT", seed, dict(n), flush=True)
