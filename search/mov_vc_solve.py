"""H-0002, VCUtM: find two far moves that put Mario to the LEFT of the lagging camera axis, by input only.

    python search/mov_vc_solve.py [max results] -> runs/mov_vc_plans.json   (offline, deterministic, no emulator)

Source facts used (external/sm64, US):
- act_walking has no check for a missing floor (mario_actions_moving.c:777-838). Turning is at most 0x800 per frame (:462).
- A ground quarter step to a place without floor leaves Mario where he is and keeps his speed (mario_step.c:277, :333).
- A quarter step over a floor more than 100 lower moves him there and ends the step (mario_step.c:287-296).
- load_object_collision_model uses the distance stored at the end of the object's previous update, so the elevator is
  still solid in every parallel universe during leg 1 and the frame after it (surface_load.c:754-784).
- The focus moves 0.8 of the way to Mario each frame while the Fixed camera stays put (camera.c:2940-2950).
Plan: last long jump at poll p; 5 landing frames and earlier ones, k of them with the stick held (speed x0.98 each); then walk and turn
in place; leg 1 steps onto the elevator's parallel image; turn in place in the air; leg 2 leaves to the left.
"""
import json
import math
import sys
import numpy as np
from mov_common import ROOT
from mov_geom import Level

f4 = np.float32
g = Level("vcutm", 1)
V = {2228: -674814.5, 2230: -1012219.375, 2232: -1518328.0, 2234: -2277491.25, 2236: -3416233.75}
for p in (2238, 2240, 2242):
    V[p] = float(f4(V[p - 2]) * f4(1.5))
START = (1351.3, -6503.0)
YAW0 = -2188
CAM = (651.0, -5803.0)
# Elevator top: centre x 1459 - 235 = 1224 or 1459 + 235 = 1694, half sizes 154*1.2 (x) and 255*1.2 (z) after its 90 deg yaw.
PLAT = (1224 - 180, 1224 + 180, -6256 - 303, -6256 + 303)
LAST_LEG1 = 2248      # the platform turns from the frame after; Mario must not be standing on it then


def s16f(v):
    v = int(v) & 0xFFFF
    return v - 65536 if v & 0x8000 else v


def vel(v, yaw):
    a = ((yaw & 0xFFFF) >> 4) * 2 * math.pi / 4096
    return f4(f4(v) * f4(math.sin(a))) / f4(4), f4(f4(v) * f4(math.cos(a))) / f4(4)


def on_plat(x, z, margin=0):
    x, z = s16f(x), s16f(z)
    return PLAT[0] + margin < x < PLAT[1] - margin and PLAT[2] + margin < z < PLAT[3] - margin


def walk(pos, v, yaw, plat, y):
    """One ground step: (new pos, steps taken, 'stay' | 'plat' | 'left')."""
    x, z = f4(pos[0]), f4(pos[1])
    dx, dz = vel(v, yaw)
    n = 0
    for _ in range(4):
        nx, nz = f4(x + dx), f4(z + dz)
        if plat and on_plat(nx, nz):
            x, z, n = nx, nz, n + 1
            continue
        fl = g.floor(float(nx), y, float(nz))
        if fl is None:
            return (float(x), float(z)), n, "plat" if n else "stay"
        if y > fl[0] + 100:
            return (float(nx), float(nz)), n + 1, "left"
        x, z, n = nx, nz, n + 1
    return (float(x), float(z)), n, "plat"


def side(m, f):
    """Camera-space x of Mario (negative = left) and distance along the view."""
    fx, fz, mx, mz = f[0] - CAM[0], f[1] - CAM[1], m[0] - CAM[0], m[1] - CAM[1]
    r = math.hypot(fx, fz)
    return (-fz * mx + fx * mz) / r, (fx * mx + fz * mz) / r


def fly(pos, v, yaw, y):
    """One air frame: new position and number of quarter steps over a floor (an empty target ends the speed)."""
    x, z = f4(pos[0]), f4(pos[1])
    dx, dz = vel(v + 2, yaw)
    for n in range(4):
        nx, nz = f4(x + dx), f4(z + dz)
        if g.floor(float(nx), y, float(nz)) is None:
            return (float(x), float(z)), n
        x, z = nx, nz
    return (float(x), float(z)), 4


def turn(pos, v, yaw, target, plat, y, limit):
    """Yaws for turning in place to the frame before target; None if some step on the way is not empty."""
    out = []
    while True:
        diff = s16f(target - yaw)
        if abs(diff) <= 0x800:
            return out
        yaw = s16f(yaw + (0x800 if diff > 0 else -0x800))
        if len(out) >= limit or walk(pos, v, yaw, plat, y)[2] != "stay":
            return None
        out.append(yaw)


if __name__ == "__main__":
    want = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    plans, leg1s, raw = [], 0, 0
    for p, v0 in V.items():
        for k in range(5 + (p - 2206) // 2 + 1):   # one landing frame between long jumps since poll 2206, five at the end
            v = v0
            for _ in range(k):
                v = float(f4(v) * f4(0.98))
            if walk(START, v, YAW0, True, -850)[2] != "stay":
                continue
            for y1 in range(-32768, 32768, 16):
                p1, n1, r1 = walk(START, v, y1 + 8, True, -830)
                if r1 != "plat" or math.hypot(p1[0], p1[1]) < 100000 or not on_plat(p1[0], p1[1], 25):
                    continue
                raw += 1
                path1 = turn(START, v, YAW0, y1 + 8, True, -830, 9)
                if path1 is None or not path1:
                    continue
                leg1 = p + 10 + len(path1)          # turn at p+6, kick p+7, landing p+8 to p+10, walk from p+11
                if leg1 > min(LAST_LEG1, p + 14):
                    continue
                leg1s += 1
                for y2 in range(-32768, 32768, 16):
                    p2, n2, r2 = walk(p1, v, y2 + 8, False, -800)
                    if r2 != "left":
                        continue
                    path2 = turn(p1, v, y1 + 8, y2 + 8, False, -800, 16)
                    if path2 is None or len(path2) < 1:
                        continue
                    f = START
                    for q in [p1] * (len(path2) + 1) + [p2]:
                        f = (f[0] + .8 * (q[0] - f[0]), f[1] + .8 * (q[1] - f[1]))
                    x, z = side(p2, f)
                    p3, n3 = fly(p2, v, y2 + 8, -800)
                    f = (f[0] + .8 * (p3[0] - f[0]), f[1] + .8 * (p3[1] - f[1]))
                    x3, z3 = side(p3, f)
                    p4, n4 = fly(p3, v, y2 + 8, -800) if n3 == 4 else (p3, 0)
                    f = (f[0] + .8 * (p4[0] - f[0]), f[1] + .8 * (p4[1] - f[1]))
                    x4, z4 = side(p4, f)
                    if min(x, x3) <= -80000 and z >= 22000 and z3 >= 22000:
                        plans.append({"p": p, "k": k, "v": v, "yaw1": y1 + 8, "path1": path1, "m1": p1, "yaw2": y2 + 8,
                                      "path2": path2, "m2": p2, "x": round(x), "z": round(-z),
                                      "x3": round(x3), "x4": round(x4), "n3": n3, "n4": n4, "leg2_poll": leg1 + len(path2) + 1})
    plans.sort(key=lambda q: (q["leg2_poll"], min(q["x3"], q["x4"])))
    (ROOT / "runs/mov_vc_plans.json").write_text(json.dumps(plans[:2000]))
    print("raw leg 1", raw, "reachable in time", leg1s, "plans", len(plans))
    for q in plans[:want]:
        print({k: q[k] for k in ("p", "k", "v", "yaw1", "yaw2", "x", "x3", "x4", "n3", "n4", "leg2_poll")}, [round(c) for c in q["m1"] + q["m2"]])
