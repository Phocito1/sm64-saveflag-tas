# Copy of scripts/s07_make.py for the review: also prints every plan that fails from the state (search tool, L2).
"""S-07: many varied inputs (random C buttons, R from a random poll) for the survival rate. Same tool as s07_try.py; keeps only those whose far step works from the state. S-07: play plans of s07_plan.cpp (one far step in the last frame before the elevator turns). SEARCH TOOL: states of an input-only run, aiming from the state, no RAM writes (L2).
    python scripts/s07_make.py <chains.json> <index> <plan seconds> <seed> <plans to play> <out dir> [far poll]
Writes full input lists from power-on to <out dir>/<name>.json (input only; play them with s07_play.py). R is held from poll0 + 12."""
import json, pathlib, subprocess, sys
import os
sys.path.insert(0, r'C:\data\N64\scripts')
import su_patch  # noqa: F401
import su_lib
import n64
from n64 import A, Z, sym
from su_blj import FIRST, start, s16
from tas import MARIO
from mov_vc_try import aim

R, ROOT = 0x0010, su_lib.ROOT


def look(t):
    m = t.m
    mo, lk = m.u32(MARIO + 0x88), sym("gLakituState")
    fl = m.u32(MARIO + 0x68)
    return dict(poll=len(t.log), vi=m.vi, act=f"{t.action:08x}", pos=[round(a) for a in t.pos], v=round(t.speed), yaw=t.yaw, fl=round(m.f32(MARIO + 0x70)), ty=m.u16(fl) if fl else -1,
                cam=[round(m.f32(mo + 0x54 + 4 * i)) for i in range(3)], lak=[round(m.f32(lk + 0x8C + 4 * i)) for i in range(3)], op=m.u16(sym("sDelayedWarpOp")), tm=m.u16(sym("sDelayedWarpTimer")))


if __name__ == "__main__":
    q = json.load(open(ROOT / sys.argv[1]))[int(sys.argv[2])]
    secs, seed, count, out = sys.argv[3], sys.argv[4], int(sys.argv[5]), ROOT / sys.argv[6]
    far = int(sys.argv[7]) if len(sys.argv) > 7 else 2302
    out.mkdir(parents=True, exist_ok=True)
    t = start()
    s0, rows = t.save(), []
    for v in q["input"]:
        t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
        rows.append((len(t.log), t.action, t.speed, t.pos, v >> 16))
    k = next(k for k, r in enumerate(rows) if not r[4] & A and r[1] == 0x479 and r[2] < -250 and all(abs(s[3][0] - r[3][0]) + abs(s[3][2] - r[3][2]) < .01 for s in rows[k:]))
    t.load(s0)
    for v in q["input"][:k + 1]:
        t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
    st, p0 = t.save(), len(t.log)
    print("start", look(t), "speed", t.speed, flush=True)
    # camera place: hold R from p0 + 12
    for i in range(1, 18):
        t.step(Z | (A if i % 2 else 0) | (R if i >= 12 else 0))
    c = look(t)
    print("camera", c, flush=True)
    print('args', rows[k][3][0], rows[k][3][2], t.yaw, rows[k][2], p0, far, c['lak'], flush=True)
    a = [str(ROOT / "runs/s07/s07_plan3.exe"), str(ROOT / "runs/s07/tables.bin"), secs, seed, repr(rows[k][3][0]), repr(rows[k][3][2]), str(t.yaw), repr(rows[k][2]), str(p0), str(far), str(c["lak"][0]), str(c["lak"][2])] + sys.argv[8:9]
    r = subprocess.run(a, capture_output=True, text=True)
    print(r.stderr.strip(), flush=True)
    P = [json.loads(l) for l in r.stdout.splitlines()]
    P.sort(key=lambda p: not p["exit"])
    import random
    rng, made, tried = random.Random(int(seed)), 0, 0
    rng.shuffle(P)
    P = [p for p in P if p["exit"]]
    CB = (0x0008, 0x0004, 0x0002, 0x0001)
    for p in P:
        if made >= count:
            break
        tried += 1
        t.load(st)
        yaw, sg, dec = t.yaw, {p0 + 1 + 2 * i: g for i, g in enumerate(p["signs"])}, set(p["dec"])
        r0, press = rng.randint(p0 + 12, p0 + 34), {w: rng.choice(CB) for w in rng.sample(range(p0 + 2, far - 1), rng.randint(0, 9))}
        for w in range(p0 + 1, far + 1):
            b = Z | (R if w >= r0 else 0) | press.get(w, 0)
            if w in sg:
                t.step(b | A, *(aim(t, s16(yaw + (0 if sg[w] > 0 else 0x8000))) if sg[w] else (0, 0)))
            else:
                t.step(b, 0, -80 if w in dec else 0)
        l = look(t)
        if abs(l["pos"][2]) < 60e6 or l["cam"][0] > -79200:
            print('FAIL', tried, l['pos'], 'v', l['v'], 'cam', l['cam'], 'floor', l['fl'], 'plan', {k: x for k, x in p.items() if k not in ('signs', 'dec')}, 'decs', len(p['dec']), flush=True)
            continue
        after = [(R | (rng.choice(CB) if rng.random() < .3 else 0)) << 16 for _ in range(5)]      # no effect on this check: the save state is left here
        name = f"{pathlib.Path(sys.argv[1]).stem}_{sys.argv[2]}_{seed}_{made}"
        su_lib.save(out / f"{name}.json", t.log + after, name=name, note="S-07: input only from power-on; made with a save state (search tool)", plan=p, far=far, r0=r0, press=press, cam=l["cam"], lak=l["lak"])
        made += 1
        print(name, "tried", tried, l["pos"], l["cam"], "r0", r0, flush=True)
    print("made", made, "of", tried)
