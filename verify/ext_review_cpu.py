"""Skeptic checks of N-08.
    python verify/ext_review_cpu.py recount                 offline: trials, far trials, and how many started from a state that was already far
    python verify/ext_review_cpu.py plant                   own planted events (L2, RAM writes) while a logged far trial is played, keys as left by earlier trials
    python verify/ext_review_cpu.py replay <seed> <count>   random logged trials again from their states: is the logged distance real?
Logs go to runs/ext_review/cpu_<mode>.txt"""
import collections
import glob
import json
import pathlib
import random
import sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import numpy as np  # noqa: E402
out = open(ROOT / f"runs/ext_review/cpu_{sys.argv[1]}.txt", "w")


def say(*a):
    print(*a, file=out, flush=True)


rows = [dict(json.loads(l), file=pathlib.Path(f).name) for f in sorted(glob.glob(str(ROOT / "runs/ext/fuzz_*.jsonl"))) for l in open(f)]
prof = {}
for l in open(ROOT / "runs/ext/profile.jsonl"):
    r = json.loads(l)
    prof[r[0]] = r


def movie_far(p):                       # where the plain movie has Mario at poll p
    r = prof.get(p)
    return None if r is None else max(abs(r[5]), abs(r[7]))


if sys.argv[1] == "recount":
    say("profile row example", next(iter(prof.items())))
    c, ex = collections.Counter(), collections.defaultdict(collections.Counter)
    for r in rows:
        far = r["far"] > 32767
        m = movie_far(r["first"]) or 0
        k = "start already far in the movie" if m > 32767 else "start near"
        c["trials"] += 1
        c["far"] += far
        c[k] += 1
        c[k + ", far"] += far
        ex[r["st"]][k] += 1
        ex[r["st"]][k + ", far"] += far
        # did the trial end up somewhere the movie itself does not go in the same window?
        w = [movie_far(p) or 0 for p in range(r["first"], r["first"] + r["polls"])]
        c["far and farther than the movie ever is in the same polls"] += far and r["far"] > 1.01 * max(w)
        c["far trials that stopped"] += far and r["stuck"]
    say(dict(c))
    for k, v in ex.items():
        say("  ", k, dict(v))
    far = [r for r in rows if r["far"] > 32767]
    say("distinct (start, farthest rounded to 100) among far trials", len({(r["first"], round(r["far"], -2)) for r in far}), "distinct starts", len({r["first"] for r in far}))
    say("farthest values most common", collections.Counter(r["far"] for r in far).most_common(12))
    say("event kinds over all trials", collections.Counter(e["kind"] for r in rows for e in r["ev"]))
    sys.exit()

from ext_lib import KEYS, MARIO, RUNS, Ext, addr, read, sym  # noqa: E402
from ext_replay import inputs  # noqa: E402
c = Ext()
c.frame(5)
base = np.load(KEYS)
T = sym("gGlobalTimer")


def go(r, plant=None, at=0, reset=False):
    c.back(read(RUNS / f"st_{r['first']}.bin"))
    if reset:
        c.reset_keys(base)
    c.on(True)
    c.events()
    t = inputs(r)
    c.movie([0] * r["first"] + t + [t[-1]] * 400)
    far = vis = still = 0
    last, done, own = -1, False, 0
    while c.polls < r["first"] + len(t) and vis < 8 * len(t) and still < 40:
        if plant and not done and c.polls >= r["first"] + at:
            plant()
            done = True
        c.frame()
        vis += 1
        g = c.u32(T)
        still, last = (still + 1 if g == last else 0), g
        x, y, z, v = c.mario()
        d = max(abs(x), abs(z))
        far = max(far, d)
        own = max(own, d) if c.polls > r["first"] + 1 else own
    return far, own, still >= 40, c.events()


if sys.argv[1] == "replay":
    rng = random.Random(int(sys.argv[2]))
    pick = rng.sample([r for r in rows if r["far"] > 32767], int(sys.argv[3]))
    ok = 0
    for r in pick:
        far, own, stop, ev = go(r)
        same = abs(own - r["far"]) < 2 or abs(far - r["far"]) < 2
        ok += same
        say("SAME" if same else "DIFF", r["file"], r["n"], "first", r["first"], "logged far", r["far"], "now", round(own), "movie at start", round(movie_far(r["first"]) or 0),
            "stop logged/now", r["stuck"], stop, "bad kinds", [e["kind"] for e in ev if e["kind"] in "WTRJ"])
    say("same distance", ok, "of", len(pick))
else:
    # first run 12 ordinary trials without a reset, so the known-key set is as used up as in the real fuzz
    rng = random.Random(4)
    hop = [r for r in rows if "tail" in r and r["far"] > 32767 and not r["stuck"] and r["farpolls"] > 30 and r["level"] in (16, 19)]
    c.reset_keys(base)
    for r in rng.sample(hop, 12):
        go(r)
    r = rng.choice(hop)
    say("host trial", r["file"], r["n"], "first", r["first"], "far", r["far"], "cells", r["cells"], "level", r["level"])
    OBJ = addr("gObjectPool")

    def free_object():
        """an object slot that is not Mario"""
        me = c.u32(MARIO + 0x88)
        return next(OBJ + s * 0x260 for s in range(240) if c.u16(OBJ + s * 0x260 + 0x74) & 1 and OBJ + s * 0x260 != me)

    plants = {
        "none": None,
        "camera pointer of the area -> save buffer (stores go to the flags)": lambda: c.w32(addr("gCamera"), 0x80207700),
        "display list head -> stage select byte": lambda: c.w32(addr("gDisplayListHead"), sym("gDebugLevelSelect") & ~7),
        "Mario body state -> save flags": lambda: c.w32(MARIO + 0x98, 0x80207700),
        "Mario body state -> 0x80700000": lambda: c.w32(MARIO + 0x98, 0x80700000),
        "Mario body state -> code": lambda: c.w32(MARIO + 0x98, sym("bhv_end_peach_loop")),
        "Mario's object pointer -> another live object (claimed blind spot)": lambda: c.w32(MARIO + 0x88, free_object()),
        "Mario's floor pointer -> 0x80700000": lambda: c.w32(MARIO + 0x68, 0x80700000),
    }
    seen = None
    for k, p in plants.items():
        far, own, stop, ev = go(r, p, at=20)
        s = {(e["kind"], e["pc"], e["to"]) for e in ev}
        if seen is None:
            go(r)                       # once more, so everything the host trial does is known
            seen = s
        new = [e for e in ev if (e["kind"], e["pc"], e["to"]) not in seen]
        say("PLANT", k, "| far", round(own), "stopped", stop, "| new kinds", dict(collections.Counter(e["kind"] for e in new)))
        for e in [e for e in new if e["kind"] in "WTNRJ"][:4]:
            say("     ", e["kind"], e["pc"], "<-", e["ra"], e["addr"], e["to"], e["val"])
