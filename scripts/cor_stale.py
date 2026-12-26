"""Which loads pick up an object pointer whose slot has been unloaded since the pointer was stored?  (event P)
    python scripts/cor_stale.py movie | fuzz <seed> <minutes>      -> runs/cor/stale_<mode>_<seed>.jsonl
Positive control is built in: 'movie' first plants a stale gMarioPlatform (L2)."""
import collections, json, random, sys, time
import numpy as np
from cor_lib import RUNS, Cor, read
from cor_syms import addr
from far_lib import random_inputs
import m64lib
from n64 import pad
mode = sys.argv[1]; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0; minutes = float(sys.argv[3]) if len(sys.argv) > 3 else 60
c = Cor(); c.frame(5); c.reset_keys(np.load(RUNS / "keys_movie.npy"))
mv = m64lib.load(); states = sorted(int(p.stem[3:]) for p in RUNS.glob("st_*.bin")); states = [s for s in states if s >= 1000]
out = open(RUNS / f"stale_{mode}_{seed}.jsonl", "a"); rnd = random.Random(seed)
def go(p, inp, n, plant=None):
    c.back(read(RUNS / f"st_{p}.bin")); c.on(False); c.events(); c.watch(); c.movie(inp)
    if plant: c.w32(addr("gMarioPlatform"), plant)      # untagged on purpose: a RAM write is not a store
    p0 = c.polls; v = 0
    while c.polls < p0 + n and v < 6 * n: c.frame(); v += 1
    ev = [e for e in c.events() if e["kind"] == "P"]
    out.write(json.dumps(dict(state=p, ev=ev, polls=c.polls - p0, watch={k: w[:2] for k, w in c.watch().items() if w[1] > -10 ** 11})) + "\n"); out.flush()
    return ev
if mode == "movie":
    for p in states: print(p, len(go(p, mv, 100)), flush=True)
else:
    end = time.time() + 60 * minutes; n = 0
    while time.time() < end:
        p = rnd.choice(states); s = rnd.getrandbits(32)
        c.back(read(RUNS / f"st_{p}.bin")); k = c.polls
        go(p, [0] * k + (random_inputs(s, 140) if s % 3 else [pad(random.Random(s + i // 3).getrandbits(16) & 0xE03F, random.Random(s + i // 20).choice([-80, 0, 80]), random.Random(s - i // 20).choice([-80, 0, 80])) for i in range(140)]) + [0] * 100000, 140); n += 1
    print("trials", n)
