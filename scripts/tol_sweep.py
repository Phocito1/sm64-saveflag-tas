"""RESEARCH ONLY (forced RDRAM writes, L2). Junk sweep over RDRAM with an automatic progress detector (scripts/tol_lib.py).

    python scripts/tol_sweep.py random <out.jsonl> <seed> <seconds> <state>             stratified: a random 64 KB bank below the framebuffers, a random
                                                                                       8-aligned address, 8 or 0x20 bytes, random or picture junk
    python scripts/tol_sweep.py dense <out.jsonl> <seed> <lo> <hi> <step> <len> <state> <part> <parts>   every step, picture and random junk
"""
import sys
import time

from tol_lib import *

mode, out, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
state = sys.argv[5] if mode == "random" else sys.argv[8]
R, pics = random.Random(seed), rows()
L = Lab((state,))
VIS = {"vcutm": 260, "moat": 260, "base": 260}[state]
f = open(out, "a")


def junk(kind, n):
    if kind == "rand":
        return R.randbytes(n)
    p = R.choice(pics)
    o = 2 * R.randrange((len(p) - n) // 2)
    return p[o:o + n]


def one(a, n, kind):
    b = junk(kind, n)
    q = L.trial(state, [(a, b)], vis=VIS)
    f.write(json.dumps(dict(a=a, n=n, k=kind, s=state, d=b.hex(), **{x: q[x] for x in ("tags", "dead", "stars", "flags", "file", "path", "act", "v")})) + "\n")
    f.flush()


L.ctl[state] = L.trial(state, [], vis=VIS)
f.write(json.dumps(dict(control=True, s=state, **L.ctl[state])) + "\n")
if mode == "random":
    t0 = time.time()
    while time.time() - t0 < float(sys.argv[4]):
        one(R.randrange(0x39) * 0x10000 + 8 * R.randrange(0x2000 - 4), R.choice((8, 32)), R.choice(("rand", "pic")))
else:
    lo, hi, step, n = (int(x, 0) for x in sys.argv[4:8])
    part, parts = int(sys.argv[9]), int(sys.argv[10])
    for i, a in enumerate(range(lo, hi, step)):
        if i % parts == part:
            one(a, n, "rand")
            one(a, n, "pic")
# control again: the states and the movie still give the same result
q = L.trial(state, [], vis=VIS)
f.write(json.dumps(dict(control=True, same=q["path"] == L.ctl[state]["path"] and q["act"] == L.ctl[state]["act"], s=state)) + "\n")
print("done", mode, seed)
