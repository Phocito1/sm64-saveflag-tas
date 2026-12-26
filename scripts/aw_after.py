"""S-04 step 4: inputs AFTER the write. For inputs whose second task ends quickly, the third and later tasks derail too while the far sound plays. Search the polls after the write.
SEARCH ONLY: save states (L2).   python scripts/aw_after.py <seconds> <seed> <out prefix> <ga prefix> [only flags]
Candidates: every distinct (flags, slot, echo) of the ga logs with a door bit and a quick second task. For each, evolve polls 2310 to 2330: keep what ran longest.
A try stops when the game stood still for 60 video frames or ran 200 game frames."""
import collections
import glob
import json
import pathlib
import random
import sys
import time
import rsp_vk  # noqa: F401
import m64lib
from aw_run import HEAD, R
from n64 import N64, sym
seconds, seed, pre, ga = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
only = sys.argv[5] if len(sys.argv) > 5 else ""
out = pathlib.Path(f"{pre}.{seed}.jsonl")
rng = random.Random(f"{seed}/{sum(1 for _ in open(out)) if out.exists() else 0}")
f, log = open(out, "a"), open(f"{pre}.{seed}.log", "a")
head = m64lib.headset()[:HEAD]
m, T = N64(), sym("gGlobalTimer")
m.movie(head + [R] * 3000)
while m.polls < HEAD:
    m.frame()
st0 = m.save()
P0, P1 = 2308, 2332
cands, n = {}, collections.Counter()
A, B, Z, ST = (x << 16 for x in (0x8000, 0x4000, 0x2000, 0x1000))
CC = [x << 16 for x in (8, 4, 2, 1)]


def load_cands():
    for g in glob.glob(ga + ".*.jsonl"):
        for l in open(g):
            if not l.endswith("\n"):
                continue
            r = json.loads(l)
            b = r["second"] or {}
            if r["alive"] is None or not r["flags"].startswith(only):
                continue
            k = (r["flags"], (b.get("read") or ["-"])[0], b.get("hot", "-"))
            if k not in cands:
                t = [int(v, 16) for v in r["tail"]]
                m.load(st0)
                m.movie(head + t + [R] * 3000)
                while m.polls < P0:
                    m.frame()
                cands[k] = dict(tail=t, state=m.save(), best=(0, 0), pool=[], tries=0)
                print("candidate", k, "of", len(cands), file=log, flush=True)


def entry():
    v = 0 if rng.random() < .25 else R
    for b, p in ((A, .15), (B, .12), (Z, .12), (ST, .06)):
        if rng.random() < p:
            v |= b
    if rng.random() < .3:
        v |= rng.choice(CC)
    if rng.random() < .4:
        v |= rng.choice((0x0050, 0x00B0, 0x5000, 0xB000, 0x3838, 0xC838, 0x38C8, 0xC8C8))
    return v


def run(c, aft):
    m.load(c["state"])
    e = head + c["tail"][:P0 - HEAD] + aft + [R] * 3000
    m.movie(e)
    m.dma_log(True)
    bad, last, since, worst, flags, vw = [], m.u32(T), m.vi, 0, None, None
    while True:
        m.frame()
        lg = m.dma_log(True)
        for x in lg:
            if x[4] and (not bad or bad[-1][0] != x[7]):
                bad.append((x[7], m.vi, hex(x[1])))
        if bad and flags is None:
            flags = m.u32(0x80207708)
            t0, vw = m.u32(T), m.vi
            if not flags & 0xA0:
                return None
        t = m.u32(T)
        if t != last:
            worst = max(worst, m.vi - since)
            last, since = t, m.vi
        if m.vi - since > 60:
            break
        if flags is None and m.polls > 2316:
            return None
        if flags is not None and t - t0 > 200:
            break
    return dict(frames=m.u32(T) - t0, worst=worst, stopped=m.vi - since > 60, flags0=f"{flags:08x}", flags=f"{m.u32(0x80207708):08x}", bad=bad[-12:], nbad=len({b[0] for b in bad}), vi=m.vi - vw, level=m.s16(sym("gCurrLevelNum")))


t0, tl = time.time(), 0
while time.time() - t0 < seconds:
    if time.time() - tl > 60:
        load_cands()
        tl = time.time()
        print(round(time.time() - t0), dict(n), {"/".join(k): (c["best"][0], c["tries"]) for k, c in cands.items()}, file=log, flush=True)
    if not cands:
        time.sleep(5)
        continue
    # spread tries over the candidates, more on those that ran longer
    k = rng.choices(list(cands), [1 + min(c["best"][0], 30) / 3 for c in cands.values()])[0]
    c = cands[k]
    base = c["tail"][P0 - HEAD:] + [R] * 60
    base = base[:P1 - P0]
    if c["pool"] and rng.random() < .7:
        fr, aft = rng.choice(c["pool"][-8:])
        aft = list(aft)
        for _ in range(rng.randint(1, 4)):
            i = rng.randint(max(2, fr - 1), min(P1 - P0 - 1, fr + 5))
            aft[i] = entry()
    else:
        aft = [v if i < 2 or rng.random() < .3 else entry() for i, v in enumerate(base)]
        if rng.random() < .5:
            i = rng.randint(2, 6)
            aft = base[:i] + [entry()] * (rng.randint(1, 6))
            aft += base[len(aft):]
    r = run(c, aft)
    c["tries"] += 1
    n["tries"] += 1
    if r is None:
        n["write lost"] += 1
        continue
    good = bool(int(r["flags"], 16) & 0xA0) and not r["stopped"]
    n["goes on"] += not r["stopped"]
    n["goes on with door bit"] += good
    if (r["frames"], 0) > c["best"] or r["frames"] == c["best"][0] and rng.random() < .1 or good:
        c["best"] = max(c["best"], (r["frames"], 0))
        c["pool"].append((min(P1 - P0 - 7, max(2, r["frames"] + 2)), aft))
        c["pool"].sort(key=lambda x: x[0])
    if r["frames"] >= 8 or good or r["frames"] >= c["best"][0]:
        f.write(json.dumps(dict(cand=k, good=good, tail=[f"{v:08x}" for v in c["tail"][:P0 - HEAD] + aft], **r)) + "\n")
        f.flush()
    if good:
        print("GOES ON", k, r, file=log, flush=True)
print("DONE", round(time.time() - t0), dict(n), file=log, flush=True)
