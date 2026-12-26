"""S-07: from the landing of a good chain (facing -122) try other sticks in the first jumps, for more speed. SEARCH TOOL (state of an input-only run, plain build).
    python scripts/s07_refine.py <chains.json> <indices> <out.json> <seconds> <seed>"""
import json, random, sys, time
import su_patch  # noqa: F401
import su_lib
from n64 import A, Z
from su_blj import FIRST, start, s16, show
from mov_vc_try import aim

LJ, LAND = 0x03000888, 0x00000479
Q = json.load(open(su_lib.ROOT / sys.argv[1]))
idx, out, secs, r = [int(i) for i in sys.argv[2].split(",")], su_lib.ROOT / sys.argv[3], float(sys.argv[4]), random.Random(int(sys.argv[5]))
t = start()
s0, S, best, n, t0, fails = t.save(), [], [], 0, time.time(), {}
for i in idx:
    t.load(s0)
    for v in Q[i]["input"][:Q[i]["land"] - FIRST]:
        t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
    print(i, show(t), flush=True)
    S.append((i, t.save()))
while time.time() - t0 < secs:
    n += 1
    i, s = r.choice(S)
    t.load(s)
    bends, why = [], None
    p = r.random()
    for k in range(1, 100):
        if k % 2:
            b = r.choice((0, 0x600, -0x600, 0x1000, -0x1000)) if r.random() < p else 0
            bends.append(b)
            t.step(Z | A, *aim(t, s16(t.yaw + 0x8000 + b)))
        else:
            t.step(Z)
        if t.action != LAND:
            why = "off"
            break
        if t.speed < -585000:
            break
    if why:
        fails[len(t.log)] = fails.get(len(t.log), 0) + 1
        continue
    q = dict(src=i, yaw=t.yaw, done=len(t.log), last=t.speed, end=t.pos, input=t.log[FIRST:], land=Q[i]["land"], bends=bends)
    if q["yaw"] == -122 and 1055 < q["end"][0] < 1192:
        best.append(q)
        best.sort(key=lambda q: (q["done"], q["last"]))
        best = best[:60]
        json.dump(best, open(out, "w"))
    if n % 25 == 0:
        print(round(time.time() - t0), n, len(best), [(q["done"], round(q["last"]), round(q["end"][0])) for q in best[:4]], flush=True)
print("finished", n, "failed at", fails)
