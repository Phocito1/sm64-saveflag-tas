"""Summarise the RSP writes in runs/pan_sweep.json (forced runs made by pan_sweep.py) against the map symbols."""
import collections
import json
from n64 import ROOT, symbols

rows = json.load(open(ROOT / "runs/pan_sweep.json"))
forced = [r for r in rows if not r.get("control")]
starts = sorted((v & 0x7FFFFF, k) for k, v in symbols().items() if 0x80000000 <= v < 0x80400000)


def near(a):
    best = None
    for v, k in starts:
        if v > a:
            break
        best = (v, k)
    return f"{best[1]}+{a - best[0]:x}" if best else "vectors"


c = collections.Counter()
for r in forced:
    for dram, sp, length, count, skip, pc, task in {tuple(x) for x in r["new"]}:
        c[dram, length, count, skip, pc] += 1
print("forced runs", len(forced), "distinct write shapes", len(c), "truncated lists", sum(r["new_count"] > 60 for r in forced))
for (dram, length, count, skip, pc), n in c.most_common(60):
    print(f"{n:4d}x dram {dram:06x} len {length + 8:x} rows {count + 1} skip {skip:x} pc {pc:03x}  {near(dram)}")
hit = [r for r in forced for x in r["new"]
       if any(x[0] + k * (x[2] + 8 + x[4]) <= 0x33B250 < x[0] + k * (x[2] + 8 + x[4]) + x[2] + 8 for k in range(x[3] + 1))]
print("runs with a write covering 0x33b250:", len(hit))
