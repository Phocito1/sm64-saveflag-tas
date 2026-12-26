"""S-06: keep a key hit alive (recipe of S-04): change only the polls around and after the write. SEARCH ONLY (states, L2).
    python scripts/sh_after.py <seconds> <seed> <picture or all> [fast]      -> runs/sh/after.<seed>.jsonl (every try that keeps the write and goes on)
Poll 2294 is the poll of the first derail (tail index 55); 2293 (54) is the last that can change the first write. fast = only hits with door bit, drained moat, under 50 stars."""
import collections
import glob
import json
import random
import sys
import time
import sh_lib as H
from sh_lib import L, D, R, HEAD
secs, seed, want, fast = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3], "fast" in sys.argv
rng, t0, w, out, C, n, say = random.Random(seed), time.time(), H.World(), open(D / f"after.{seed}.jsonl", "a"), {}, collections.Counter(), 0
CC = [x << 16 for x in (8, 4, 2, 1)]


def cands():
    for g in sorted(glob.glob(str(D / "hits.*.jsonl"))):
        for l in open(g):
            if not l.endswith("\n"):
                continue
            j = json.loads(l)
            v = int(j["flags"], 16)
            if not j["key"] or want not in ("all", j["pic"]) or fast and not (v & 0x80 and v & 0x200 and j["stars"] < 50):
                continue
            k = j["pic"], j["flags"], str(j["odd"][1:3])
            if k not in C:
                C[k] = dict(j, st=None, tries=0, best=0, good=0, plans=first())


def first():
    """Single C buttons first, then R released, then random mixtures."""
    q = [{55: c | R} for c in CC] + [{56: c | R} for c in CC] + [{55: 0}, {54: 0}, {55: 0, 56: 0}] + [{54: c | R} for c in CC[:2]] + [{55: c | R, 57: c | R} for c in CC[:2]]
    return q


def mix():
    p = {}
    for i in range(54, 62):
        if rng.random() < .45:
            v = 0 if rng.random() < .25 else R
            v |= rng.choice([0] + CC * 2 + [0x80000000, 0x40000000, 0x20000000])
            if rng.random() < .3:
                v |= rng.choice((0x0050, 0x00B0, 0x5000, 0xB000))
            p[i] = v
    return p


while time.time() - t0 < secs:
    cands()
    if time.time() - say > 60:
        say = time.time()
        print(round(say - t0), dict(n), {(k[0], k[1], c["odd"][1][0]): (c["tries"], c["good"]) for k, c in C.items()}, flush=True)
    todo = [c for c in C.values() if c["good"] < 3 and c["tries"] < 160]
    if not todo:
        time.sleep(5)
        continue
    c = min(todo, key=lambda c: c["tries"] + 40 * c["good"])
    t = [int(v, 16) for v in c["tail"]] + [R] * 6
    if c["st"] is None:
        c["st"] = w.tail_state(c["tail"], 53)
    p = c["plans"].pop(0) if c["plans"] else mix()
    for i, v in p.items():
        t[i] = v
    a = w.play(c["st"], t, cap=150, long=90)
    c["tries"] += 1
    n["tries"] += 1
    if not a or not a["changed"] or int(a["save"][16:24], 16) & 0xA0 == 0:
        n["write lost"] += 1
        continue
    n["kept"] += 1
    if a["alive"]:
        n["GOES ON"] += 1
        c["good"] += 1
        fl, s = L.stars(bytes.fromhex(a["save"]))
        out.write(json.dumps(dict(HIT=a["wr"], pic=c["pic"], end=hex(a["end"]), flags=f"{fl:08x}", stars=s, save=a["save"], odd=a["odd"], alive=True, key=True, tag="after " + str({k: f"{v:08x}" for k, v in p.items()}), plan=c["plan"], tail=[f"{v:08x}" for v in t])) + "\n")
        out.flush()
        print("GOES ON", c["pic"], f"{fl:08x}", {k: f"{v:08x}" for k, v in p.items()}, a["odd"][1:4], flush=True)
print("RESULT", dict(n), flush=True)
