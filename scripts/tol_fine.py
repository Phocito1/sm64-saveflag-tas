"""RESEARCH ONLY (forced RDRAM writes, L2). Fine test of the promising places: every 8-aligned start, writes of 8 and 0x20 bytes, random and
picture junk. Also 0x50 bytes for the first fill. Detector: scripts/tol_lib.py.

    python scripts/tol_fine.py <out.jsonl> <state> <fills> <lo:hi> [lo:hi ...]
"""
import sys

from tol_lib import *

out, state, fills = sys.argv[1], sys.argv[2], int(sys.argv[3])
R, pics = random.Random(5), rows()
L = Lab((state,))
VIS = 260
L.ctl[state] = L.trial(state, [], vis=VIS)
f = open(out, "a")
f.write(json.dumps(dict(control=True, s=state, **L.ctl[state])) + "\n")
for z in sys.argv[4:]:
    lo, hi = (int(v, 16) for v in z.split(":"))
    for a in range(lo, hi, 8):
        for n in (8, 0x20, 0x50):
            for i in range(fills if n < 0x50 else 2):
                if i % 2:
                    p = R.choice(pics)
                    o = 2 * R.randrange((len(p) - n) // 2)
                    b = p[o:o + n]
                else:
                    b = R.randbytes(n)
                q = L.trial(state, [(a, b)], vis=VIS)
                f.write(json.dumps(dict(a=a, n=n, k="pic" if i % 2 else "rand", s=state, d=b.hex(),
                                        **{x: q[x] for x in ("tags", "dead", "stars", "flags", "file", "path", "act", "v")})) + "\n")
                f.flush()
