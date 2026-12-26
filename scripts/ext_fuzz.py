"""N-08 fuzz: input-only trials that start in the fast stretches of the US 1 Key movie and must reach |x| or |z| > 32767.

    python scripts/ext_fuzz.py <tag> <seed> <minutes>      -> runs/ext/fuzz_<tag>_<seed>.jsonl  (append; a rerun continues with new trials)
Starts from save states of the input-only movie (search only). A hit counts as input-only from power-on after ext_replay.py has shown it.
No RAM writes. One JSON line per trial: "far" is only measured after the first changed input.
"""
import json
import math
import random
import sys
import time

import numpy as np

import m64lib
from ext_lib import KEYS, RUNS, Ext, name, read, sym
from n64 import A, B, CD, CL, CR, CU, L, R, START, Z, pad

STRETCH = {"vcutm": (2212, 2248, 74), "moat": (2402, 2430, 60), "bitfs": (3536, 3574, 60)}
KINDS = ["stick", "stick", "jumps", "cbuttons", "pause", "mash", "nudge", "release"]
MOVIE = m64lib.load()


def near(r, v, amount):
    s = lambda b: (b ^ 0x80) - 0x80
    x, y = s(v >> 8 & 0xFF), s(v & 0xFF)
    return pad(v >> 16, max(-128, min(127, x + r.randint(-amount, amount))), max(-128, min(127, y + r.randint(-amount, amount))))


def tail(kind, first, n, s):
    """Inputs for polls first .. first + n - 1. Deterministic in its arguments."""
    r = random.Random(s)
    keep = r.randint(0, 24) if kind != "nudge" else 0          # movie input kept before the change
    hold = R if kind != "release" and r.random() < .85 else 0   # R keeps the camera fixed
    drop = r.randint(5, 40) if kind == "release" else 10 ** 9
    out = [MOVIE[first + i] for i in range(keep)]
    ang = r.random() * 2 * math.pi
    while len(out) < n:
        k = r.choice((1, 1, 2, 3, 5, 9, 16))
        if r.random() < .5:
            ang = r.random() * 2 * math.pi
        elif r.random() < .5:
            ang = round(ang / (math.pi / 4)) * math.pi / 4 + r.gauss(0, .05)
        mag = r.choice((0, 127, 127, 127, 60, 20))
        x, y = round(mag * math.cos(ang)), round(mag * math.sin(ang))
        for i in range(k):
            p = first + len(out)
            h = hold if len(out) < drop else 0
            if kind == "nudge":
                v = MOVIE[p] if r.random() < .8 else near(r, MOVIE[p], 30) ^ (r.choice((0, 0, A, B, Z)) << 16)
            elif kind == "stick":
                v = pad(h | (r.choice((A, A, B, Z, 0)) if r.random() < .25 else 0), x, y)
            elif kind in ("jumps", "release"):
                v = pad(h | Z * (r.random() < .5) | (A if i % 2 == 0 else 0), x, y)
            elif kind == "cbuttons":
                v = pad(h | r.choice((0, CU, CD, CL, CR, CU | R, L)) | (A if r.random() < .3 else 0), x, y)
            elif kind == "pause":
                v = pad(h | (START if r.random() < .3 else 0) | (A if r.random() < .25 else 0), x, r.choice((y, -80, 80)))
            else:
                v = pad((r.getrandbits(16) & r.getrandbits(16) & 0xFF3F) | h, x, y)
            out.append(v)
    return keep, out[:n]


def run(c, first, n, t, watch=None):
    """Play movie up to first, then t. Returns facts; far position only counts from the first changed poll."""
    T, FL = sym("gGlobalTimer"), sym("gMarioStates") + 0x68
    c.movie([0] * first + t + [0] * 100000)
    change = first + next((i for i in range(n) if t[i] != MOVIE[first + i]), n)
    last, stuck, vis, far, fast, cells, farpolls, old, nofloor = -1, 0, 0, 0.0, 0.0, set(), 0, -1, 0
    while c.polls < first + n and vis < 8 * n and stuck < 40:
        c.frame()
        vis += 1
        g = c.u32(T)
        stuck, last = (stuck + 1 if g == last else 0), g
        if c.polls == old or c.polls <= change:
            continue
        old = c.polls
        x, y, z, v = c.mario()
        d = max(abs(x), abs(z))
        far, fast = max(far, d), max(fast, abs(v))
        nofloor += c.u32(FL) == 0
        if d > 32767:
            farpolls += 1
            cells.add((round(x / 65536), round(z / 65536)))
        if watch:
            watch(x, y, z, v)
    return dict(change=change, polls=c.polls - first, stuck=stuck >= 40, far=round(far), fast=round(fast), farpolls=farpolls, cells=len(cells), nofloor=nofloor, level=c.s16(sym("gCurrLevelNum")))


def main():
    tag, seed, minutes = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
    path = RUNS / f"fuzz_{tag}_{seed}.jsonl"
    done = len(path.read_text().splitlines()) if path.exists() else 0
    rnd = random.Random(seed * 100003 + done)
    c = Ext(); c.frame(5); c.reset_keys(np.load(KEYS))
    cache = {}; end = time.time() + 60 * minutes; n = done
    with open(path, "a") as out:
        while time.time() < end:
            st = rnd.choice(sorted(STRETCH)); lo, hi, length = STRETCH[st]
            first = rnd.choice([p for p in range(lo, hi + 1) if (RUNS / f"st_{p}.bin").exists()])
            kind, s = rnd.choice(KINDS), rnd.getrandbits(32)
            if first not in cache:
                cache[first] = read(RUNS / f"st_{first}.bin")
            c.back(cache[first]); c.on(True); c.events(); c.watch()
            keep, t = tail(kind, first, length, s)
            r = run(c, first, length, t)
            ev = c.events(); n += 1
            out.write(json.dumps(dict(n=n, st=st, first=first, kind=kind, s=s, keep=keep, **r, watch={k: w[:2] for k, w in c.watch().items() if w[1] > -10 ** 11}, ev=ev)) + "\n")
            out.flush()
    (RUNS / f"fmax_{tag}_{seed}.json").write_text(json.dumps({f"{a:08x}": [name(a), v] for a, v in c.fmax().items()}))
    print("trials", n)


if __name__ == "__main__":
    main()
