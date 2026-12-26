"""S-01: which sounds can late button patterns reach? Per kind of plan: random plan, camera and speed decays, then late C-down patterns; the list end and the RSP state of each are recorded together.
    python scripts/fast_calib.py <seconds> <seed> <filter>      appends runs/fast/joint/<kind>.<seed>.jsonl  {v: variant, base: [end, state, picture], s: [[end, state], ...], real: [[end, picture], ...]}; new states go to runs/fast/jstates/
SEARCH ONLY: starts from a save state of an input-only run (L2)."""
import collections
import glob
import json
import random
import sys
import time
import fast_lib as L
from fast_plans import wanted, first
from pair_late import patterns, press
from n64 import CL, CR

secs, seed, filt = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
D, t0, rng = L.P.ROOT / "runs/fast", time.time(), random.Random(seed)
w, E = L.World(), L.Eval()
KIND = collections.defaultdict(list)
for p in glob.glob(str(D / "plans.*.jsonl")):
    for l in open(p):
        for q in json.loads(l)["plans"]:
            if wanted(q, filt, rng):
                KIND[first(q)[1], q["p"], q["yaw1"], q["yaw2"], round(q["v"], -4)].append(q)
(D / "joint").mkdir(exist_ok=True)
(D / "jstates").mkdir(exist_ok=True)


def state(snap):
    i, k = E.add(snap)
    if i < 0:
        return None
    p = D / "jstates" / f"{k}.z"
    if not p.exists():
        p.write_bytes(E.dump(i))
    E.d.fe_drop(i)
    return k


fams, bad, v = [k for k in KIND if '_'.join(map(str, k)) in L.GOOD and (len(sys.argv) < 6 or '_'.join(map(str, k)).split('_')[3] in sys.argv[5])], collections.Counter(), 0
while time.time() - t0 < secs:
    fam = rng.choice([k for k in fams if bad[k] < 2])
    pl, r0, cam, q = dict(rng.choice(KIND[fam])), rng.randint(2212, 2234), {}, rng.randint(2192, 2200)
    while q < r0:
        if rng.random() < .8:
            cam[q] = rng.choice((CL, CR))
        q += rng.randint(2, 9)
    x = w.make(pl, r0, 0 if pl["xs"][1] <= -79900 else 1, cam)
    if not x:
        bad[fam] += 1
        continue
    bad[fam] = -99
    tail, mid = x
    a = None if len(sys.argv) > 4 else w.play(mid, tail, snap=True, cap=2)
    if not a and len(sys.argv) < 5:
        continue
    v += 1
    ln = len(tail)
    st, S, real = w.tail_state(tail, ln - 17), [], []
    for i, s in enumerate(rng.sample(patterns(ln - 16, ln - 7), int(sys.argv[4]) if len(sys.argv) > 4 else 24)):
        t2 = press(tail, s)
        b = w.sound(st, t2)
        if b:
            S.append([b[0], state(b[1])])
        if i < 2 and len(sys.argv) < 5:
            c = w.play(st, t2, cap=2)
            real.append(c and [c["end"], c["pic"]])
    open(D / "joint" / ("_".join(map(str, fam)) + f".{seed}.jsonl"), "a").write(json.dumps(dict(v=v, base=a and [a["end"], state(a["snap"]), a["pic"]], s=S, real=real)) + "\n")
print("RESULT", seed, v, flush=True)
