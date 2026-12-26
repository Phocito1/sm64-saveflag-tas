"""S-07 COPY of su_chain2.py, only the launch facing is limited to -352 to -337 (a single far step then gives a far pan, see s07_plan.py). S-05 part 2: long jump chain on the VCUtM elevator that starts earlier than the movie's. SEARCH TOOL (save states of an input-only run, plain build, no RAM writes); see su_blj.py.
    python scripts/su_chain2.py <out.json> <seconds> [seed]
Polls are those of the new menu head (movie poll + 53). The movie: first long jump 2207, landing 2227 with speed -14.5, speed -674814 at poll 2281 and there y -984."""
import json
import random
import sys
import time
import su_patch  # noqa: F401
import su_lib
from su_blj import start, show, s16, FIRST
from n64 import A, Z
from mov_vc_try import aim

out, secs = su_lib.ROOT / sys.argv[1], float(sys.argv[2])
IDLE, WALK, LJ, LAND = 0x0C400201, 0x04000440, 0x03000888, 0x00000479
r, t, t0, best = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 5), start(), time.time(), []


def chain(q, bend):
    """Press A every second frame, stick back in the jump frames (turned by bend), until the speed is beyond 585000 or he falls off."""
    for n in range(1, 90):
        t.step(Z | A if n % 2 else Z, *(aim(t, s16(t.yaw + 0x8000 + bend)) if n % 2 else (0, 0)))
        if t.action != LAND:
            return dict(q, fail=("air " if t.action == LJ else "off ") + show(t))
        if t.speed < -585000:
            return dict(q, done=len(t.log), last=t.speed, end=t.pos, input=t.log[FIRST:])
    return dict(q, fail="slow " + show(t))


for v in su_lib.head()[FIRST:2193]:
    t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)     # as in the movie: landing ends, the stop frame sets his speed to 0, the pause menu sets the R camera to Fixed (needed)
roots = []
s = t.save()
for sx, sy in ((8, 0), (0, 8), (-8, 0), (0, -8), (9, 9), (-9, -9)):      # one slow step, brake, idle: from idle he faces any way at once
    t.load(s)
    t.step(0, sx, sy)
    while t.action != IDLE and len(t.log) < 2202:
        t.step()
    print("idle after", (sx, sy), show(t), flush=True)
    roots.append(t.save())
ys = {}
c = {"runs": 0, "no jump": 0, "no landing": 0, "chains": 0, "done": 0}
while time.time() - t0 < secs:
    c["runs"] += 1
    t.load(r.choice(roots))
    y, wait, d, k1, k2, sw = r.randint(-330, -60), r.choice((0, 0, 0, 1, 2)), r.choice((3, 3, 4)), r.randint(0x8800, 0xBC00), r.randint(0x8800, 0xBC00), r.randint(0, 22)
    for i in range(wait):
        t.step()
    turn = r.choice((-1, 1))                       # first frame from idle faces any way at once, then 0x800 a frame: this reaches facings the stick alone cannot give
    a1 = r.randint(-384, -304) - turn * 0x800 * (d - 1)
    for i in range(d):
        t.step(0, *aim(t, s16(a1) if i == 0 else s16(t.yaw + turn * 0x3000)))
    y1 = t.yaw
    if not -400 <= y1 <= -290:
        c['yaw'] = c.get('yaw', 0) + 1
        ys[y1] = ys.get(y1, 0) + 1
        continue
    zs = r.randint(-900, 900)
    t.step(Z, *aim(t, s16(y1 + zs)))
    t.step(Z | A, *aim(t, s16(y1 + 0x8000)))
    if t.action != LJ:
        c["no jump"] += 1
        continue
    launch, n = len(t.log), 0
    while t.action == LJ and n < 30:
        n += 1
        t.step(Z, *aim(t, s16(t.yaw + (k1 if n <= sw else k2))))
    if t.action != LAND:
        c["no landing"] += 1
        continue
    ys[t.yaw] = ys.get(t.yaw, 0) + 1
    if not -352 <= t.yaw <= -337 or t.pos[0] > 1165:
        c['other'] = c.get('other', 0) + 1
        if c['other'] % 20 == 1:
            print(ys, round(t.pos[0]), flush=True)
        continue
    c["chains"] += 1
    bend = r.choice((0x1000, 0x1800, 0x2000, 0x2800, 0x3000))
    q = chain(dict(launch=launch, walk=d, wait=wait, yaw=t.yaw, air=[k1, k2, sw], bend=bend, land=len(t.log), v=round(t.speed, 1), pos=[round(a) for a in t.pos]), bend)
    if "done" in q:
        c["done"] += 1
        best.append(q)
        best.sort(key=lambda q: (q["done"], q["last"]))
        json.dump(best, open(out, "w"))
    if "done" in q or c["chains"] % 15 == 1:
        print(round(time.time() - t0), c, {k: v for k, v in q.items() if k != "input"}, flush=True)
print("other facings", ys)
print("finished", c, "best", {k: v for k, v in best[0].items() if k != "input"} if best else None)









