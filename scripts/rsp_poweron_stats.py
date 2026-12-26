"""Summary of a scripts/rsp_poweron.py output, and comparison with the state-load search it came from.

    python scripts/rsp_poweron_stats.py <poweron.jsonl> [farm.jsonl]
"""
import collections
import json
import sys

rows = [json.loads(v) for v in open(sys.argv[1])]
farm = [json.loads(v) for v in open(sys.argv[2])] if len(sys.argv) > 2 else None
hit = [r for r in rows if r["first"] is not None]
print("replays", len(rows), "derailed", len(hit), "alive", sum(r["alive"] for r in hit))


def index(r):
    x = [q[1] for q in r["far"][:1]]  # first far position seen
    return int((0.5 + x[0] / 132000) * 0.9922 * 10 + 0.039) if x else None


tab = collections.defaultdict(lambda: [0, 0])
for r in hit:
    i = index(r)
    tab[i if i is None or i > -6 else -6][0] += 1
    tab[i if i is None or i > -6 else -6][1] += r["alive"]
print("by approximate pan index of the first far position (Mario's world x, camera ignored; -6 = -6 and below):",
      {k: tuple(v) for k, v in sorted(tab.items(), key=lambda q: str(q[0]))})
print("distinct first commands", len({(d.get("cmd"), d.get("handler")) for r in hit for d in r["odd"][:1]}),
      "distinct list ends", len({r["odd"][0]["end"] for r in hit if r["odd"]}))
adr = collections.Counter((hex(w[0]), w[2], w[3]) for r in hit for d in r["odd"] for w in d["writes"] if w[5])
print("writes after a list-end read:", adr.most_common(40))
near = [(r["line"], hex(w[0])) for r in hit for d in r["odd"] for w in d["writes"] if 0x33B000 <= w[0] < 0x33B400]
print("writes in 0x33B000-0x33B3FF:", near)
if farm:
    c = collections.Counter()
    same = 0
    for r in rows:
        q = farm[r["line"]]
        c["farm " + ("alive" if q["alive"] else "hang"), "power-on " + ("alive" if r["alive"] else "hang" if r["first"] is not None else "no derail")] += 1
        if r["odd"] and q["odd"]:
            a, b = r["odd"][0], q["odd"][0]
            same += (a["end"], a.get("cmd"), a.get("handler")) == (b["end"], b.get("cmd"), b.get("handler"))
    print("state-load result against power-on result:", dict(c))
    print("same list end and same first command:", same, "of", len(rows))
for r in hit:
    if r["alive"]:
        print("ALIVE line", r["line"], "level", r["level"], "far", r["far"][:3])
        for d in r["odd"][:8]:
            print("    task", d["task"], "end", hex(d["end"] or 0), d.get("cmd"), d.get("handler"), "long", d["long"],
                  [(hex(w[0]), w[2], w[3]) for w in d["writes"][:3]])
