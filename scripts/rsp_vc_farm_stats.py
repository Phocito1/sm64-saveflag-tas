"""Summary of runs/rsp_vc_farm.jsonl.* : survival by pan index, picture commands, and how close pictures are to the six-pixel write.

    python scripts/rsp_vc_farm_stats.py [prefix]
"""
import collections
import glob
import json
import sys
import zlib

import numpy as np

from rsp_colours import NEED, report

prefix = sys.argv[1] if len(sys.argv) > 1 else "C:/data/N64/runs/rsp_vc_farm.jsonl"
CLEAN = set(range(0x1D8, 0x210, 4)) | set(range(0x238, 0x258, 4)) | set(range(0x274, 0xAFC, 4)) | set(range(0xB00, 0xE98, 4)) | \
    {0x44, 0x48, 0x54, 0x58, 0x118, 0x11C, 0x120, 0x134, 0x138, 0x268}
rows = [json.loads(v) for p in sorted(glob.glob(prefix + ".*")) for v in open(p) if v.endswith("}\n")]
print("derailed runs", len(rows), "alive", sum(r["alive"] for r in rows))
idx = lambda r: int((0.5 + min(r["xs"][1:3]) / 132000) * 0.9922 * 10 + 0.039)
tab = collections.defaultdict(lambda: [0, 0])
ok = collections.Counter()
last = collections.Counter()
for r in rows:
    i = idx(r)
    i = i if i > -6 else "-6 and below"
    tab[i][0] += 1
    tab[i][1] += r["alive"]
    tasks = collections.OrderedDict()
    for d in r["odd"]:
        tasks.setdefault(d["task"], []).append(d)
    first = next(iter(tasks.values()))[0]
    if first.get("handler"):
        t = int(first["handler"], 16) & 0xFFC
        ok["predicted clean" if t in CLEAN else "predicted not clean", "later task seen" if len(tasks) > 1 or r["alive"] else "stopped in first"] += 1
    last["alive" if r["alive"] else "stopped in derailed task %d" % len(tasks)] += 1
print("by planned pan index (lowest of the first two far frames):", {k: tuple(v) for k, v in sorted(tab.items(), key=str)}, "(runs, alive)")
print("first picture command:", dict(ok))
print("where it ended:", dict(last))
cmds = collections.Counter((d["cmd"], d["handler"]) for r in rows for d in r["odd"][:1] if d.get("cmd"))
print("distinct first picture commands", len(cmds), "distinct list ends", len({d["end"] for r in rows for d in r["odd"][:1] if d["end"]}))
adr = collections.Counter((w[0], w[2], w[3]) for r in rows for d in r["odd"] for w in d["writes"] if w[5] and w[0] < 0x400000)
print("writes below 4 MB after a list-end read:", [(hex(a), hex(l), n, c) for (a, l, n), c in adr.most_common(25)])
print("  of these at or above 0x25c00:", [(hex(a), hex(l), n, c) for (a, l, n), c in adr.most_common() if a >= 0x25C00][:25])
pics = [(k, np.frombuffer(zlib.decompress(bytes.fromhex(r["pic"])), ">u2").astype(np.uint32).reshape(-1, 320)) for k, r in enumerate(rows)]
report(pics)
best = collections.Counter()
for k, v in pics:
    d = rows[k]["odd"][0]
    if not d.get("cmd"):
        continue
    f, i = v.ravel(), (d["row"] - 0x3B5000) // 2 - 158 * 320
    need = [i + 1608 + (int(d["cmd"][:2], 16) & 0x7F), i + 1576, i + 1577, i + 1545, i + 1546]
    if need[0] < f.size:
        best[tuple(k2 for k2, (n, g) in zip(need, NEED.items()) if g(np.array([f[k2]]))[0]) and
             " + ".join(n for k2, (n, g) in zip(need, NEED.items()) if g(np.array([f[k2]]))[0])] += 1
print("conditions met at the exact pixels the RSP read:", dict(best))
even = sum(int((v & 1 == 0).sum()) for _, v in pics)
print("pixels with lowest bit 0:", even, "of", sum(v.size for _, v in pics))
print("alive runs:", [(r["seed"], r["p"], idx(r), r["odd"][0].get("cmd"), r["odd"][0].get("handler")) for r in rows if r["alive"]])
