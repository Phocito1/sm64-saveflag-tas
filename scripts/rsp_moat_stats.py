"""Summary of runs/rsp_moat_*.jsonl.* (candidates found with state loads).

    python scripts/rsp_moat_stats.py <prefix>
"""
import collections
import glob
import json
import sys

from rsp_lib import symbolize

rows = [json.loads(v) for p in glob.glob(sys.argv[1] + ".*") for v in open(p) if v.endswith("}\n")]
print("derailed runs", len(rows), "alive", sum(r["alive"] for r in rows), "by how", dict(collections.Counter((r["how"], r["alive"]) for r in rows)))
idx = lambda r: int((0.5 + r["low_x"] / 132000) * 10)
tab = collections.defaultdict(lambda: [0, 0, set()])
for r in rows:
    t = tab[idx(r)]
    t[0] += 1
    t[1] += r["alive"]
    t[2].add(r["low_x"])
for i in sorted(tab, reverse=True):
    print(f"index {i} (from lowest x): runs {tab[i][0]} alive {tab[i][1]} distinct x {len(tab[i][2])}")
print("derailed tasks per run", sorted(collections.Counter((r["derailed"], r["alive"]) for r in rows).items()))
pic = collections.Counter()
ex = {}
for r in rows:
    for d in r["odd"]:
        if d.get("cmd"):
            nxt = tuple((w[0], w[2], w[3]) for w in d["writes"] if w[5])[:2]
            k = (d["line"], d["x"], d["cmd"], d["handler"], nxt, bool(d["imem"]), d["long"] > 1)
            pic[k] += 1
            ex.setdefault(k, []).append(r["alive"])
print("distinct picture commands", len(pic))
for k, n in pic.most_common(45):
    w = " ".join(f"{a:06x}+{l:x}*{c}({symbolize(a) if a < 0x400000 else 'out'})" for a, l, c in k[4])
    print(f"  {n:4d} alive {sum(ex[k])} line {k[0]} x {k[1]} cmd {k[2]} handler {k[3]} -> {w or 'no write'}{' IMEM' if k[5] else ''}{' chain' if k[6] else ' single'}")
print("alive runs")
for r in rows:
    if r["alive"]:
        print("  ", r["seed"], r["trial"], r["how"], r["src"], r["first"], "x", r["low_x"], "poll", r["at"], "act", r["act"], "tasks", r["derailed"],
              [(d.get("cmd"), d.get("handler"), [hex(w[0]) for w in d["writes"][:3]], d["long"]) for d in r["odd"][:4]])
low = collections.Counter((w[0], w[1], w[2], w[3], w[5]) for r in rows for d in r["odd"] for w in d["writes"] if w[0] < 0x400000)
print("writes below 4 MB:")
for w, n in low.most_common(40):
    print(f"  {n:4d} {w[0]:06x} {symbolize(w[0])} <- {w[1]:04x} len {w[2]:x} rows {w[3]} {'after list-end read' if w[4] else ''}")
