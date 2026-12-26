"""S-06: collect pictures on the short setup. SEARCH ONLY (save states, L2). One trunk (camera polls up to SPLIT), several twigs (R poll, later camera polls).
    python scripts/sh_farm.py <seconds> <seed> [plan files ..]      -> runs/sh/pics.<seed>.jsonl/.bin; real writes into the save block -> runs/sh/hits.<seed>.jsonl
The picture depends on the camera only (S-01, runs/tmp/fast_bo.py), the sound mostly on the plan and the late C-down presses."""
import collections
import json
import random
import sys
import time
import zlib
import sh_lib as H
from sh_lib import L, D

secs, seed = float(sys.argv[1]), int(sys.argv[2])
t0, rng, w, K = time.time(), random.Random(seed), H.World(), H.pool(*sys.argv[3:])
idx, binf, log = open(D / f"pics.{seed}.jsonl", "a"), open(D / f"pics.{seed}.bin", "ab"), open(D / f"hits.{seed}.jsonl", "a")
SPLIT, n, lap, seen, twigs, say, clock = H.BASE + 15, collections.Counter(), collections.Counter(), set(), 0, 0, time.time()


def tick(k):
    global clock
    lap[k] += time.time() - clock
    clock = time.time()


while time.time() - t0 < secs:
    if time.time() - say > 60:
        say = time.time()
        print(round(say - t0), dict(n), {k: round(v) for k, v in lap.items()}, flush=True)
    if not twigs:
        fam = rng.choice(list(K))
        pl = rng.choice(K[fam])
        cam0 = H.cams(rng, H.BASE + 2, SPLIT + 1, .85)
        try:
            tr = w.trunk(pl, cam0, SPLIT)
        except RuntimeError:
            continue
        twigs = 8
        tick("trunk")
    twigs -= 1
    r0 = rng.randint(SPLIT + 1, pl["p"] - 4)
    cam = {**cam0, **H.cams(rng, SPLIT + 1, r0, .85)}
    n["twigs"] += 1
    x = w.twig(tr, SPLIT, pl, r0, 0, cam)
    tick("make")
    if not x:
        n["missed"] += 1
        continue
    a = w.play(w.plain.save(), x[0], cap=1)                   # state 8 polls before the end: same picture as from an earlier state in 6 of 6 (runs/sh/t_late.py)
    tick("play")
    if not a:
        n["no derail"] += 1
        continue
    n["derails"] += 1
    info = dict(plan=pl, r0=r0, kick=0, cam={str(k): v for k, v in cam.items()})
    if a["changed"]:
        fl, st = L.stars(bytes.fromhex(a["save"]))
        spray = sum(q[1] * (q[2] + 1) for q in a["wr"]) > 0x4000
        n["sprays" if spray else "HITS"] += 1
        if not spray:
            log.write(json.dumps(dict(HIT=a["wr"], pic=a["pic"], end=hex(a["end"]), flags=f"{fl:08x}", stars=st, key=bool(fl & 0xA0), odd=a["odd"], tag="farm", plan=info, tail=x[0])) + "\n")
            log.flush()
            print("HIT", a["pic"], hex(a["end"]), f"{fl:08x}", a["wr"][:2], flush=True)
    if a["pic"] in seen:
        n["old picture"] += 1
        continue
    seen.add(a["pic"])
    n["pictures"] += 1
    z = zlib.compress(a["fb"][640 * 180:640 * 212], 6)          # only the lines that matter
    off = binf.tell()
    binf.write(z)
    binf.flush()
    idx.write(json.dumps(dict(pic=a["pic"], fam=fam, off=off, len=len(z), strip=[180, 212], end=a["end"], **info, tail=x[0])) + "\n")
    idx.flush()
print("RESULT", seed, dict(n), {k: round(v) for k, v in lap.items()}, flush=True)
