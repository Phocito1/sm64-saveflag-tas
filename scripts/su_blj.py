"""S-05 part 2: start the long jump chain on the VCUtM elevator EARLIER than the movie. The movie waits there for the elevator to turn at the top; the glitch does not need the top.
SEARCH TOOL: branches from save states of an input-only run (plain build, no RAM writes). Results are input lists, checked from power-on afterwards.
    python scripts/su_blj.py walk            fastest way from the landing (poll 2183) to a long jump with speed > 10 facing north      -> runs/su/blj_walk.json
    python scripts/su_blj.py fly             all of them: long jump with the stick back, landing on the elevator                      -> runs/su/blj_fly.json
Polls are those of the new menu head (movie poll + 53)."""
import json
import sys
import su_patch  # noqa: F401
import su_lib
from tas import Tas, MARIO
from n64 import A, Z
from mov_vc_try import aim

FIRST = 2183


def s16(v):
    v &= 0xFFFF
    return v - 65536 if v & 0x8000 else v


def feed(t, e):
    for v in e:
        t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)


def start(poll=FIRST):
    t = Tas()
    feed(t, su_lib.head()[:poll])
    return t


def key(t):
    m = t.m
    return t.action, t.yaw, round(t.speed, 1), m.u16(MARIO + 0x18), m.u16(MARIO + 0x1A), round(t.pos[0]), round(t.pos[2])


def show(t):
    fl = t.m.f32(MARIO + 0x70)
    return f"{len(t.log)} act {t.action:08x} ({t.pos[0]:.0f},{t.pos[1]:.0f},{t.pos[2]:.0f}) v {t.speed:.1f} yaw {t.yaw} fl {fl:.0f}"


def walk(last=2204, yaws=(-6000, -2188, 0, 3000)):
    t = start()
    print(show(t))
    layer, out = [t.save()], []
    seen = set()
    while layer and len(t.log) <= last and len(layer) < 4000:
        new = []
        for s in layer:
            t.load(s)
            if t.action == 0x04000440 and t.speed > 10.7 and abs(t.yaw) < 9000:
                y = t.yaw
                t.step(Z, 0, 0)
                if t.action == 0x04808459 and t.speed >= 10.0:
                    a = t.speed
                    t.step(Z | A, *aim(t, y))
                    if t.action == 0x03000888:
                        out.append(dict(poll=len(t.log), yaw=y, v=t.speed, crouch=a, pos=t.pos, fl=t.m.f32(MARIO + 0x70), input=t.log[FIRST:]))
                        continue
                t.load(s)
            for w in (None,) + tuple(yaws):
                t.load(s)
                t.step(0, *((0, 0) if w is None else aim(t, w)))
                k = key(t)
                if k in seen or t.pos[1] < -2500:
                    continue
                seen.add(k)
                new.append(t.save())
        layer = new
        if layer:
            t.load(layer[0])
        print(len(t.log), "states", len(layer), "long jumps", len(out), min((o["poll"] for o in out), default=None), flush=True)
        if out and len(t.log) > min(o["poll"] for o in out) + 1:
            break
    out.sort(key=lambda o: (o["poll"], -o["v"]))
    json.dump(out, open(su_lib.ROOT / "runs/su/blj_walk.json", "w"))
    for o in out[:12]:
        print({k: v for k, v in o.items() if k != "input"}, [f"{v:08x}" for v in o["input"]])


def fly():
    t, res = start(), []
    s0 = t.save()
    W = json.load(open(su_lib.ROOT / "runs/su/blj_walk.json"))
    for o in W[:60]:
        for wait in (0, 2, 4, 6):
            t.load(s0)
            feed(t, o["input"])
            n = 0
            while t.action == 0x03000888 and n < 40:
                n += 1
                t.step(Z | A, *(aim(t, s16(o["yaw"] + 0x8000)) if n > wait else (0, 0)))
            if t.action == 0x00000479:
                res.append(dict(launch=o["poll"], land=len(t.log), v=t.speed, yaw=o["yaw"], pos=t.pos, wait=wait, input=t.log[FIRST:]))
            if len(res) % 40 == 1 or n >= 40:
                print(o["poll"], wait, show(t), flush=True)
    res.sort(key=lambda q: (q["land"], q["v"]))
    json.dump(res, open(su_lib.ROOT / "runs/su/blj_fly.json", "w"))
    for q in res[:15]:
        print({k: v for k, v in q.items() if k != "input"})


if __name__ == "__main__":
    {"walk": walk, "fly": fly}[sys.argv[1]]()

