"""S-06: which plans give the camera place of a picture found by sh_fast.py, and what do they really draw?  python scripts/sh_which.py <picture> <seconds>   -> runs/sh/which.<picture>.json. SEARCH ONLY (states, L2)."""
import collections, glob, json, sys, time
import sh_lib as H
from sh_lib import L, D
from sh_render import LK
pic, secs, t0 = sys.argv[1], float(sys.argv[2]), time.time()
w, E = H.World("none"), L.Eval()
E.ev.add(*L.P_first())
j = next(q for g in glob.glob(str(D / "fplaces.*.jsonl")) for q in map(json.loads, open(g)) if q["pic"] == pic)
cam, r0 = {int(a): b for a, b in j["cam"].items()}, j["r0"]
K = [q for v in H.pool().values() for q in v]
F = {h[1]: E.load(next((D / "jstates").glob(h[1] + "*.z")).read_bytes()) for h in j["hits"]}
u, good, out, N = {}, [], [], collections.Counter()
for q in K:
    u.setdefault((q["p"], json.dumps(q["signs"], sort_keys=True), q["yaw2"], q["v"]), q)
print("plans", len(K), "different", len(u), flush=True)
todo = sorted((q for q in u.values() if q["yaw2"] == j["tplan"]["yaw2"]), key=lambda q: q["v"])
n = max(1, len(todo) // 45)
for q in [todo[i] for a in range(n) for i in range(a, len(todo), n)]:
    if time.time() - t0 > secs:
        break
    g = w.g
    g.t.load(g.s)
    g.start = len(g.t.log)
    try:
        w.leg(q, 9999, cam, H.BASE, r0 - 1)
    except RuntimeError:
        N["leg failed"] += 1
        continue
    P = w.plain.read(LK + 0x0C, 12).hex()
    N["same place" if P == j["P"] else "other place"] += 1
    if P != j["P"]:
        continue
    x = w.make(q, r0, 0, cam)
    a = x and w.play(w.plain.save(), x[0], cap=1)
    if a:
        c = L.cells(E, list(F.values()), [a["fb"]], list(range(0x1D50A8, 0x1D5528, 8)), 2)
        out.append(dict(plan=q, pic=a["pic"], hits=[[hex(h[2]), f"{h[7]:08x}", L.stars(h[5:])[1]] for h in c]))
        print(round(time.time() - t0), a["pic"], q["yaw2"], q["v"], out[-1]["hits"], flush=True)
print(dict(N))
json.dump(out, open(D / f"which.{pic}.json", "w"))
