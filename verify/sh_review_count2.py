"""More recounts for S-06: drawn pictures, key places, calibration, direct plays without repeats, steering totals, and how the state hits differ from power-on."""
import ast
import collections
import glob
import json
import pathlib
import re
ROOT = pathlib.Path(__file__).resolve().parents[1]
S = ROOT / "runs/sh"
tot = collections.Counter()
G = [("1-4", range(1, 5)), ("11-15", range(11, 16)), ("21-25", range(21, 26)), ("31-35", range(31, 36)), ("41-46", range(41, 47)), ("51-55", range(51, 56)), ("61-65", range(61, 66)), ("73-76", range(73, 77)),
     ("81-83", range(81, 84)), ("101-106", range(101, 107)), ("111-112", range(111, 113)), ("131", range(131, 132))]
for name, r in G:
    a = b = 0
    for i in r:
        ls = [l for l in open(S / f"fast.{i}.log") if "'pictures'" in l]
        d = ast.literal_eval(re.search(r"\{.*?\}", ls[-1])[0]) if ls else {}
        a, b = a + d.get("pictures", 0), b + d.get("same picture", 0)
    head = [l.strip()[:150] for l in open(S / f"fast.{r[0]}.log")][:2]
    print("fast", name, "pictures", a, "repeats in the process", b, "net", a - b, head)
    tot["pictures"] += a
    tot["net"] += a - b
print(dict(tot))
pl = collections.defaultdict(set)
low = set()
for f in glob.glob(str(S / "fplaces.*.jsonl")) + [str(S / "places.jsonl")]:
    for l in open(f):
        a = json.loads(l)
        k = a.get("pic") or a.get("picture")
        for h in a["hits"]:
            w = int(h[2], 16)
            pl[pathlib.Path(f).name].add(k)
            if w & 0x80 and w & 0x200 and h[3] < 50:
                low.add((k, h[0], h[1][:5], h[2], h[3]))
print({k: len(v) for k, v in pl.items()})
print("pictures with door, moat and under 50 stars:", len({a[0] for a in low}))
for a in sorted(low):
    print("  ", a)
q = [json.loads(l) for f in sorted(S.glob("calib.*.jsonl")) for l in open(f) if l.endswith("\n")]
print("calib rows", len(q), "alive", sum(a["alive"] for a in q), "changed", sum(bool(a["changed"]) for a in q), "different states", len({a["st"] for a in q}), "most common", collections.Counter(a["st"][:10] for a in q).most_common(4),
      "ends", collections.Counter(a["end"] if isinstance(a["end"], str) else hex(a["end"]) for a in q).most_common(4))
print("example row", {k: str(v)[:80] for k, v in q[0].items()})
D = {}
n = 0
for f in sorted((S / "po").glob("d?_*.txt")):
    r = json.loads(open(f).read().split("RESULT ", 1)[1].splitlines()[0])
    k = json.dumps(json.load(open(f.with_suffix(".json")))["tail"])
    n += 1
    D.setdefault(k, []).append((r["alive"], r["odd"][0][0] if r["odd"] else None, r["pic"]))
print("direct plays", n, "different inputs", len(D), "of these alive", sum(v[0][0] for v in D.values()), "repeats that disagree", sum(len(set(v)) > 1 for v in D.values()), "list end 1d54d0", sum(v[0][1] == "0x1d54d0" for v in D.values()))
t = collections.Counter()
for g in ("st2.*.jsonl", "steer.*.jsonl"):
    for f in sorted(S.glob(g)):
        rows = [json.loads(l) for l in open(f) if l.endswith("\n")]
        print(f.name, "variants", len(rows), "sounds", sum(a.get("sounds", 0) for a in rows), "variants with hits", sum(bool(a["hits"]) for a in rows), "hits", sum(len(a["hits"]) for a in rows), dict(collections.Counter(a["pic"] for a in rows).most_common(4)))
