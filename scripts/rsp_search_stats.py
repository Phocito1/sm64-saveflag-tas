"""Summarise runs/rsp_search.jsonl.* (full core, real pictures, sound position forced).

    python scripts/rsp_search_stats.py [prefix]
"""
import collections
import glob
import json
import sys

from rsp_lib import symbolize

prefix = sys.argv[1] if len(sys.argv) > 1 else "C:/data/N64/runs/rsp_search.jsonl"
rows = []
for p in glob.glob(prefix + ".*"):
    for line in open(p):
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
print("branches", len(rows))
for x in sorted({r["x"] for r in rows}):
    rs = [r for r in rows if r["x"] == x]
    k = collections.Counter(r["kind"] for r in rs)
    reach = [r for r in rs if r["end"]]
    aft = [r for r in rs if any(w[7] for w in r["writes"])]
    aft4 = [r for r in rs if any(w[7] and w[0] < 0x400000 for w in r["writes"])]
    use = [r for r in rs if any(w[7] and 0x25C00 <= w[0] < 0x38F800 for w in r["writes"])]
    im = [r for r in rs if any(i[7] for i in r["imem"])]
    print(f"x {x}: {len(rs)} branches, kinds {dict(k)}; list-end read reached {len(reach)}; writes after it {len(aft)}, "
          f"below 4 MB {len(aft4)}, in code/data/pool {len(use)}; IMEM loads after it {len(im)}; timer>=3 {sum(r['timer'] >= 3 for r in rs)}")
print("writes after the list-end read, below 4 MB (address, dmem, len, rows, task offset)")
c = collections.Counter()
where = {}
for r in rows:
    for w in r["writes"]:
        if w[7] and w[0] < 0x400000:
            key = (w[0], w[1], w[2] + 8, w[3] + 1, w[6])
            c[key] += 1
            where.setdefault(key, (r["seed"], r["g"], r["x"]))
sel = [k for k in c if 0x25C00 <= k[0] < 0x38F800]
print("distinct", len(c), "of them in code/data/pool", len(sel))
for k in sorted(sel)[:80]:
    print(f"  {k[0]:06x} {symbolize(k[0])} <- {k[1]:04x} len {k[2]:x} rows {k[3]} task+{k[4]} n={c[k]} first seen seed,frame,x {where[k]}")
print("IMEM sources after it")
i = collections.Counter((v[0], v[1], v[2] + 8, v[3] + 1) for r in rows for v in r["imem"] if v[7])
for k, n in i.most_common(40):
    print(f"  {n:4d} {k[0]:06x} {symbolize(k[0])} -> {k[1]:04x} len {k[2]:x} rows {k[3]}")
