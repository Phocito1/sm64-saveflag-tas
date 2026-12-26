"""S-05 part 2: long jump chain on the VCUtM elevator that starts earlier than the movie's. SEARCH TOOL (save states of an input-only run, plain build, no RAM writes); see su_blj.py.
    python scripts/su_chain.py <out.json> [yaw,yaw,..]
Polls are those of the new menu head (movie poll + 53). The movie: first long jump 2207, landing 2227 with speed -14.5, speed -674814 at poll 2281 and there y -984."""
import itertools
import json
import sys
import time
import su_patch  # noqa: F401
import su_lib
from su_blj import start, feed, show, s16, FIRST
from tas import MARIO
from n64 import A, Z
from mov_vc_try import aim

out = su_lib.ROOT / sys.argv[1]
yaws = [int(v) for v in sys.argv[2].split(",")] if len(sys.argv) > 2 else [-2188, 0]
t, t0, best = start(), time.time(), []
s0 = t.save()


def chain(q):
    """Press A every second frame, stick back in the jump frames, until the speed is beyond 500000 or he falls off. The state after the landing is loaded."""
    n = 0
    while n < 80:
        n += 1
        t.step(Z | A if n % 2 else Z, *(aim(t, s16(t.yaw + 0x8000)) if n % 2 else (0, 0)))
        if t.action not in (0x00000479, 0x03000888) or t.pos[1] < -2200:
            return dict(q, fail=show(t))
        if t.action == 0x03000888:
            q["air"] = q.get("air", 0) + 1
        if t.speed < -585000 and n % 2:
            return dict(q, done=len(t.log), last=t.speed, end=t.pos, input=t.log[FIRST:])
    return dict(q, fail="slow " + show(t))


for i in range(4):
    t.step()                                    # landing ends; the stop frame sets his speed to 0
s0 = t.save()
SIDE = (0x8000, 0x7000, 0x6000, 0x9000, 0xA000)      # stick in the air, against his facing yaw
for d, y in itertools.product(range(3, 6), yaws):
    t.load(s0)
    for i in range(d):
        t.step(0, *aim(t, y))
    y1 = t.yaw
    if t.action != 0x04000440 or t.speed <= 10:
        continue
    t.step(Z)
    t.step(Z | A, *aim(t, y1))
    if t.action != 0x03000888:
        print("no long jump", d, y, show(t))
        continue
    print("launch", (d, y), show(t), round(time.time() - t0), flush=True)
    s1 = t.save()
    for k in SIDE:
        t.load(s1)
        launch, n = len(t.log), 0
        while t.action == 0x03000888 and n < 40:
            n += 1
            t.step(Z, *aim(t, s16(t.yaw + k)))
        if t.action != 0x00000479:
            print("   no landing", hex(k), show(t), flush=True)
            continue
        q = chain(dict(launch=launch, walk=d, target=y, side=k, land=len(t.log), v=round(t.speed, 1), pos=[round(c) for c in t.pos]))
        print("   ", {k: v for k, v in q.items() if k != "input"}, flush=True)
        if "done" in q:
            best.append(q)
            best.sort(key=lambda q: q["done"])
            json.dump(best, open(out, "w"))
print("finished", len(best), round(time.time() - t0))

