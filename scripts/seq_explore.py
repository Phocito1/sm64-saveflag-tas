"""State-machine explorer. Starts from polls of the US 1 Key movie (input-only prefixes) and changes the input that follows.

    python scripts/seq_explore.py <seed> <worker> <workers> <trials per window> <out.jsonl> [window length] [windows a,b,c]
Save states are used only to restart a window (search aid). Every line holds the changed input, so a hit can be replayed from power-on.
Kinds: ctl (unchanged input), start (one START press at each offset), exit (START, down, A), press (one other button), mash (random),
none (let go of everything from an offset), slip (drop or repeat polls).
Logged: any state key the movie never had, any warp edge missing from the level scripts, new save flags, faults.
"""
import json
import random
import sys
import time

from n64 import A, B, CD, CL, CR, CU, L, N64, R, START, Z, pad
from seq_lib import S, base_entries, fault, legal_edges, poll_run

seed, worker, workers, trials, out = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
LEN = int(sys.argv[6]) if len(sys.argv) > 6 else 110
base = json.load(open("runs/seq/base.json"))
known = {tuple(k) for k in base["keys"]}
legal = legal_edges()
# first poll of each window: a little before the events of runs/seq/base.txt
W = [1600, 1780, 1812, 1838, 1890, 2110, 2215, 2240, 2255, 2405, 2425, 2450, 2500, 3000, 3020, 3045, 3545, 3560, 3580, 3770, 4290, 4500, 4600,
     4625, 4690, 4790, 4850, 4900, 4950, 5040, 5075, 5130, 5280, 5300, 5320, 5480, 5545, 5610, 5640, 6450, 6480, 6680, 7340, 7560, 7590]
if len(sys.argv) > 7:
    W = [int(x) for x in sys.argv[7].split(",")]
mine = W[worker::workers]
e = base_entries() + [0] * 4000
log = open(out, "a")


def emit(**k):
    print(json.dumps(k), file=log, flush=True)


def variant(kind, i, p, rng):
    t = e[p:p + LEN]
    if kind == "start":
        t[i % 90] |= START << 16
    elif kind == "exit":
        f = i % 60
        t[f] |= START << 16
        for k in range(f + 1, LEN):
            t[k] = 0
        g = f + rng.randint(3, 14)
        for k in range(f + 2, min(g, LEN)):
            t[k] = pad(0, 0, -80)
        if g + 1 < LEN:
            t[g + 1] = pad(A)
    elif kind == "press":
        f, b = rng.randrange(90), rng.choice([A, B, Z, L, R, CU, CD, CL, CR, A | START, B | START, Z | START])
        for k in range(f, min(LEN, f + rng.choice([1, 1, 2, 5]))):
            t[k] |= b << 16
    elif kind == "mash":
        f = rng.randrange(60)
        x, y, b = 0, 0, 0
        for k in range(f, LEN):
            if rng.random() < .15:
                x, y = rng.choice([(0, 0), (80, 0), (-80, 0), (0, 80), (0, -80), (rng.randint(-80, 80), rng.randint(-80, 80))])
            b = 0 if rng.random() < .4 else rng.choice([0, A, B, Z, START, CL, CR, R, A | Z, B | Z, A | START])
            t[k] = pad(b, x, y)
    elif kind == "none":
        for k in range(i % 90, LEN):
            t[k] = 0
    elif kind == "slip":
        f, n = rng.randrange(80), rng.choice([1, 2, 3, 5, 8])
        t = (t[:f] + e[p + f + n:])[:LEN] if rng.random() < .5 else (t[:f] + [t[f]] * n + t[f:])[:LEN]
    return t


m = N64()
m.movie(e)
found, t0, done = set(), time.time(), 0
for p in mine:
    while m.polls < p:
        m.frame()
    state, vi = m.save(), m.vi
    for i in range(trials):
        rng = random.Random(f"{seed}/{p}/{i}")
        kind = "ctl" if i == 0 else ["start", "exit", "press", "mash", "none", "slip", "start", "mash"][i % 8]
        t = variant(kind, i // 8 + (45 if i % 8 == 6 else 0), p, rng)
        m.load(state)
        m.movie(e[:p] + t + [0] * 60)
        seen, was = [], S(m)
        new = {}

        def each(s):
            global was
            if s.key() not in known and s.key() not in found:
                found.add(s.key())
                new.setdefault("key", str(s))
            if s.type and not was.type and (s.dl, s.da, s.dn) not in legal.get((was.level, was.area), ()):
                new.setdefault("EDGE", f"{was} -> {s}")
            if s.flags & ~0xA1 or s.dbg or (s.credits and p < 7500):
                new.setdefault("FLAG", str(s))
            if s.special not in (0, -2, -3):
                new.setdefault("SPECIAL", str(s))
            if s.level != was.level or (s.area != was.area):
                seen.append((s.level, s.area, s.dn))
            was = s

        ok = poll_run(m, LEN + 40, each, 400)
        done += 1
        if not ok:
            new["FAULT"] = fault(m) + " | " + str(was)
        emit(p=p, i=i, kind=kind, new=new, path=seen, last=[was.level, was.area, f"{was.action:08x}", was.mode], tail=[f"{v:08x}" for v in t] if new else [])
        if not ok:  # a dead console may not come back cleanly from a state, so check that the next control still works
            m.load(state)
    m.load(state)
    m.movie(e)
    emit(window=p, done=done, sec=round(time.time() - t0), keys=len(found))
emit(end=True, done=done, sec=round(time.time() - t0))
