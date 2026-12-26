"""N-08 fuzz, second generator: steer Mario from one parallel cell to the next, input only.

    python scripts/ext_hop.py <tag> <seed> <minutes>     -> runs/ext/fuzz_<tag>_<seed>.jsonl  (same format, plus the full input tail)
Closed loop: each poll the stick is aimed at a facing whose next quarter step lands (mod 65536) near a place where the movie has stood in this level,
so there is floor. Reading RAM only guides the search; what is stored is plain controller input. No RAM writes.
"""
import json
import math
import random
import sys
import time

import numpy as np

import ext_fuzz as F
from ext_lib import KEYS, MARIO, RUNS, Ext, name, read, sym
from n64 import A, B, CD, CL, CR, CU, R, START, Z, pad

rows = [json.loads(l) for l in open(RUNS / "profile.jsonl")]
SPOT = {lv: np.array(sorted({(round(r[5] / 40) * 40, round(r[7] / 40) * 40) for r in rows if r[2] == lv and max(abs(r[5]), abs(r[7])) < 8192})) for lv in (16, 18, 19)}
YAWS = np.arange(-32768, 32768, 16) + 8
ANG = ((YAWS & 0xFFFF) >> 4) * 2 * np.pi / 4096
SIN, COS = np.sin(ANG), np.cos(ANG)
STARTS = [p for p in list(range(2224, 2250, 4)) + list(range(2402, 2431, 2)) + list(range(3544, 3575, 4)) if (RUNS / f"st_{p}.bin").exists()]
STICK = {}
for _x in range(-128, 128, 3):
    for _y in range(-128, 128, 3):
        sx, sy = (0 if abs(q) < 8 else q - 6 if q > 0 else q + 6 for q in (_x, _y))
        if sx * sx + sy * sy >= 3600:
            STICK.setdefault(round(math.atan2(sx, -sy) * 32768 / math.pi) // 64, (_x, _y))
KEYSET = np.array(sorted(STICK))
wrap = lambda v: np.mod(np.trunc(v).astype(np.int64) + 32768, 65536) - 32768
s16 = lambda v: (v + 0x8000) % 0x10000 - 0x8000


def choose(r, x, z, v, face, lv, turn):
    """Yaw near the current facing whose first quarter step lands close to a known spot."""
    d = np.abs(s16(YAWS - face))
    ok = np.nonzero(d <= turn)[0]
    px, pz = wrap(x + v * SIN[ok] / 4), wrap(z + v * COS[ok] / 4)
    ins = (np.abs(px) < 8000) & (np.abs(pz) < 8000)
    if not ins.any(): return None
    ok, px, pz = ok[ins], px[ins], pz[ins]
    s = SPOT[lv]
    q = np.min((px[:, None] - s[None, :, 0]) ** 2 + (pz[:, None] - s[None, :, 1]) ** 2, axis=1)
    k = np.argsort(q)[:6]
    return int(YAWS[ok[int(r.choice(list(k)))]])


def main():
    tag, seed, minutes = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
    path = RUNS / f"fuzz_{tag}_{seed}.jsonl"
    done = len(path.read_text().splitlines()) if path.exists() else 0
    rnd = random.Random(seed * 100003 + done)
    c = Ext(); c.frame(5); c.reset_keys(np.load(KEYS))
    cache = {}; end = time.time() + 60 * minutes; n = done; CAM, FL, T = sym("gCamera"), MARIO + 0x68, sym("gGlobalTimer")
    with open(path, "a") as out:
        while time.time() < end:
            first, s = rnd.choice(STARTS), rnd.getrandbits(32); r = random.Random(s)
            if first not in cache: cache[first] = read(RUNS / f"st_{first}.bin")
            c.back(cache[first]); c.on(True); c.events(); c.watch()
            style = r.choice(("run", "run", "jump", "camera", "pause", "wild")); hold = R if r.random() < .93 else 0; drop = r.randint(20, 60) if r.random() < .15 else 999
            t, want, left = [], None, 0
            far = fast = 0.0; cells = set(); farpolls = nofloor = stuck = vis = moves = 0; last = -1; lp = None
            while len(t) < 70 and stuck < 40:
                x, y, z, v = c.mario(); lv = c.s16(sym("gCurrLevelNum")); d = max(abs(x), abs(z))
                if d == d:
                    far, fast = max(far, d), max(fast, abs(v))
                    if d > 32767: farpolls += 1; cells.add((round(x / 65536), round(z / 65536)))
                    if lp and max(abs(x - lp[0]), abs(z - lp[1])) > 30000: moves += 1; want = None
                    lp = (x, z)
                nofloor += c.u32(FL) == 0
                face = c.s16(MARIO + 0x2E)
                if (want is None or left <= 0) and lv in SPOT and abs(v) > 1000 and d < 1e9:
                    want = choose(r, x, z, v, face, lv, r.choice((0x1000, 0x2000, 0x4000, 0x8000))); left = r.randint(6, 18)
                left -= 1
                h = hold if len(t) < drop else 0
                if want is None: sx, sy = r.choice(((0, 0), (127, 0), (-127, 0), (0, 127), (0, -127)))
                else:
                    a = s16(want - c.s16(c.u32(CAM) + 2)) // 64
                    sx, sy = STICK[int(KEYSET[np.argmin(np.abs(KEYSET - a))])]
                b = h
                if style == "jump": b |= r.choice((A, A, 0, Z | A, B))
                elif style == "camera": b |= r.choice((0, 0, CU, CD, CL, CR)) | (A if r.random() < .2 else 0)
                elif style == "pause": b |= (START if r.random() < .12 else 0) | (A if r.random() < .2 else 0)
                elif style == "wild": b |= r.getrandbits(16) & r.getrandbits(16) & 0xEF3F
                elif r.random() < .08: b |= r.choice((A, B, Z))
                t.append(pad(b, sx, sy))
                c.movie([0] * first + t + [t[-1]] * 4)
                p = c.polls
                while c.polls == p and stuck < 40:
                    c.frame(); vis += 1; g = c.u32(T); stuck, last = (stuck + 1 if g == last else 0), g
            ev = c.events(); n += 1
            out.write(json.dumps(dict(n=n, st="hop " + ("vcutm" if first < 2300 else "moat" if first < 3000 else "bitfs"), first=first, kind=style, s=s, polls=len(t), stuck=stuck >= 40, far=round(far), fast=round(fast), farpolls=farpolls,
                                      cells=len(cells), moves=moves, nofloor=nofloor, level=c.s16(sym("gCurrLevelNum")), tail=[f"{q:08x}" for q in t], watch={k: w[:2] for k, w in c.watch().items() if w[1] > -10 ** 11}, ev=ev)) + "\n")
            out.flush()
    (RUNS / f"fmax_{tag}_{seed}.json").write_text(json.dumps({f"{a:08x}": [name(a), v] for a, v in c.fmax().items()}))
    print("trials", n)


main()
