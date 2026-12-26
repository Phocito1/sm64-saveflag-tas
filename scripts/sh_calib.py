"""S-06 calibration: which list ends, RSP states and pictures does the short setup give? SEARCH ONLY (states, L2).
    python scripts/sh_calib.py <seconds> <seed> <patterns per variant> [plan files ..]
Per variant (random plan, camera, decays): one real derail with its picture, offline check with its own picture and sound, then late C-down patterns (sound only).
Appends runs/sh/joint/<kind>.<seed>.jsonl {v, base: [end, state, picture], own: [offline save block hit?], s: [[end, state], ..]}, runs/sh/calib.<seed>.jsonl (real writes), states to runs/sh/jstates."""
import json
import random
import sys
import time
import zlib
import sh_lib as H
from sh_lib import L, D
from pair_late import patterns, press

secs, seed, cnt = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
t0, rng, w, E, K = time.time(), random.Random(seed), H.World(), L.Eval(), H.pool(*sys.argv[4:])
E.ev.add(*L.P_first())
f, idx, binf = open(D / f"calib.{seed}.jsonl", "a"), open(D / f"pics.{seed}.jsonl", "a"), open(D / f"pics.{seed}.bin", "ab")
print("kinds", {k: len(v) for k, v in K.items()}, flush=True)
v = 0
while time.time() - t0 < secs:
    fam = rng.choice(list(K))
    pl = rng.choice(K[fam])
    r0 = rng.randint(H.BASE + 12, pl["p"] - 4)
    cam = H.cams(rng, H.BASE + 2, r0, .8)
    x = w.make(pl, r0, 0, cam)
    if not x:
        print("missed", pl["p"], r0, flush=True)
        continue
    tail, mid = x
    a = w.play(mid, tail, snap=True, cap=60)
    if not a:
        print("no derail", flush=True)
        continue
    v += 1
    i, k = E.add(a["snap"])
    wr = None
    if i >= 0:
        H.keep(E, i, k)
        wr = E.ev.eval(i, a["fb"])[0]
        E.d.fe_drop(i)
    ln = len(tail)
    st, S = w.tail_state(tail, ln - 17), []
    for s in rng.sample(patterns(ln - 16, ln - 7), cnt):
        b = w.sound(st, press(tail, s))
        if b and b[1] and b[0]:
            j, q = E.add(b[1])
            if j >= 0:
                H.keep(E, j, q)
                E.d.fe_drop(j)
                S.append([b[0], q])
                continue
        S.append([b[0] if b else 0, None])
    open(D / "joint" / f"{fam}.{seed}.jsonl", "a").write(json.dumps(dict(v=v, base=[a["end"], k, a["pic"]], s=S)) + "\n")
    info = dict(plan=pl, r0=r0, kick=0, cam={str(q): c for q, c in cam.items()})
    f.write(json.dumps(dict(end=hex(a["end"]), st=k, pic=a["pic"], real=a["wr"], sim=wr and wr[:6], odd=a["odd"], alive=a["alive"], changed=a["changed"], **info, tail=tail)) + "\n")
    f.flush()
    z = zlib.compress(a["fb"], 1)
    off = binf.tell()
    binf.write(z)
    binf.flush()
    idx.write(json.dumps(dict(pic=a["pic"], fam=fam, off=off, len=len(z), end=a["end"], **info, tail=tail)) + "\n")
    idx.flush()
print("RESULT", seed, v, round(time.time() - t0), flush=True)
