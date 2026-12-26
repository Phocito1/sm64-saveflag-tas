"""Controls for the store watch.  python scripts/cor_control.py
negative: the movie's own input from 8 states (nothing new expected). positive: same input with a pool counter pushed to its end (L2, RAM write)."""
import collections, sys
import numpy as np
from cor_lib import RUNS, Cor, read
from cor_syms import addr
import m64lib
c = Cor(); c.frame(5)
c.reset_keys(np.load(RUNS / "keys_movie.npy"))
mv = m64lib.load()
mv = mv[1] if isinstance(mv, tuple) else mv
def go(p, force=None, n=100):
    c.back(read(RUNS / f"st_{p}.bin")); c.on(True); c.events(); c.watch()
    c.movie(mv)
    if force:
        for nm, v in force.items(): c.w32(addr(nm), v)
    p0 = c.polls; v = 0
    while c.polls < p0 + n and v < 6 * n: c.frame(); v += 1
    ev = c.events()
    k = collections.Counter(e["kind"] for e in ev)
    top = collections.Counter((e["kind"], e["pc"].split("+")[0], e["to"]) for e in ev).most_common(6)
    print(p, force, dict(k), top, {a: b[:2] for a, b in c.watch().items()}, flush=True)
for p in (1000, 1800, 2200, 2800, 3300, 4000, 5000, 6500): go(p)
print("positive")
go(2800, {"gNumStaticSurfaces": 2298})
go(2800, {"gNumStaticSurfaceNodes": 6998})
go(1800, {"gMarioPlatform": addr("gObjectPool") + 0x260 * 239})
go(2200, {"gDebugLevelSelect": 0x00010000})