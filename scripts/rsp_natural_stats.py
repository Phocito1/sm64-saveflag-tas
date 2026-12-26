"""Group the results of rsp_natural.py by pan index (what decides the outcome).

    python scripts/rsp_natural_stats.py <file.json> [more.json]
"""
import collections
import json
import struct
import sys

from n64 import ROOT, sym

rom_table = (ROOT / "external/sm64/build/us/sm64.us.bin")
rows = [r for p in sys.argv[1:] for r in json.load(open(p)) if not r.get("control")]


def kind(r):
    bad = [o for o in r["odd"]]
    if not bad:
        return "none"
    k, vi, dram, sp, ln, cnt, skip, pc, task = bad[0]
    if k == "WRITE" and dram == 0 and any(o[0] == "LONGR" and o[3] == 0x380 and 0x1CE000 <= o[2] < 0x1D8000 for o in bad[1:3]):
        return "silent, then list end read"
    if k == "IMEM":
        return "IMEM load"
    if k.startswith("LONG"):
        return "long DMA first"
    return "write below 4 MB" if dram < 0x400000 else "write above 4 MB"


tab = collections.defaultdict(collections.Counter)
first = collections.Counter()
for r in rows:
    b = r["info"]["bad"]
    idx = int(b[0][2] * 10) if b else 0
    tab[idx][kind(r)] += 1
    if r["odd"] and kind(r) == "write below 4 MB":
        o = r["odd"][0]
        first[(o[2], o[3], o[4])] += 1
print("runs", len(rows), "hung or stalled (timer +<15 in 40 VIs)", sum(r["timer"] < 15 for r in rows))
for i in sorted(tab, reverse=True):
    print("index", i, dict(tab[i].most_common()))
print("total", dict(sum(tab.values(), collections.Counter())))
from rsp_lib import symbolize  # noqa: E402
print("first writes below 4 MB")
for (d, s, l), n in first.most_common(40):
    print(f"  {n:3d} {d:06x} {symbolize(d)} from dmem {s:03x} len {l + 8:x}")
