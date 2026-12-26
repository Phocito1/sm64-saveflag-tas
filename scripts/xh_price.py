"""S-08, offline: how common are key hits in this setup? Real states (runs/xh/jstates) x their list ends x pictures of S-06 (other view, only a price). python scripts/xh_price.py <pictures> <threads>"""
import glob, json, random, sys, time, collections, zlib
import xh_lib as H
from xh_lib import L, D
import sh_lib as SH
E = L.Eval(); E.ev.add(*L.P_first())
ks = [p.stem for p in (D / "jstates").glob("*.z")]
ids = [E.load((D / "jstates" / f"{k}.z").read_bytes()) for k in ks]
import sh_scan
rows = [(p, json.loads(l)) for p in glob.glob(str(SH.D / "pics.*.jsonl")) for l in open(p) if l.endswith("\n")]
random.Random(1).shuffle(rows)
ends = list(range(0x1D4C00, 0x1D5540, 8))
t = time.time(); n = 0; hits = []
for a in range(0, int(sys.argv[1]), 24):
    part = rows[a:a + 24]
    h = L.cells(E, ids, [sh_scan.picture(p, q) for p, q in part], ends, int(sys.argv[2]))
    n += len(ids) * len(part) * len(ends); hits += [(a + x[1], x[2], ks[ids.index(x[0])][:5], f"{x[7]:08x}", L.stars(x[5:])[1], x[4]) for x in h]
print("states", len(ids), "cells", n, "hits", len(hits), "pictures with hits", len({h[0] for h in hits}), "states with hits", collections.Counter(h[2] for h in hits).most_common(12), "s", round(time.time() - t))
for h in hits[:30]: print(h[0], hex(h[1]), *h[2:])
