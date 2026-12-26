"""S-04: probe lists. single.jsonl = one sound button at one poll in the best run; known.jsonl = every logged input of other tracks whose first task wrote the flags."""
import glob
import json
import pathlib
D = pathlib.Path("runs/aw")
base = "runs/final/saveflag_run_v2_checked.json"
e = [int(v, 16) for v in json.load(open(base))["input"]]
f, n = open(D / "single.jsonl", "w"), 0
for p in range(2283, 2310):
    for name, b in (("CD", 4), ("CU", 8), ("CR", 1), ("A", 0x8000), ("Z", 0x2000)):
        f.write(json.dumps(dict(name=f"{p}{name}", base=base, set={str(p): f"{e[p - 1] ^ b << 16:08x}"})) + "\n")
        n += 1
print("single", n)
seen, g = set(), open(D / "known.jsonl", "w")
for s in sorted(glob.glob("runs/pair/*.jsonl") + glob.glob("runs/ext_review/*.jsonl") + glob.glob("runs/fast/*.jsonl") + glob.glob("runs/rob/*.jsonl") + glob.glob("runs/pair_hit_*.json") + glob.glob("runs/pair/*.json") + glob.glob("runs/ext_review/new*.json")):
    for i, l in enumerate(open(s)):
        if "207" not in l and "2127" not in l and "pair_hit" not in s:
            continue
        try:
            q = json.loads(l)
        except ValueError:
            continue
        t = q.get("tail") if isinstance(q, dict) else None
        if not t or tuple(t) in seen:
            continue
        h = json.dumps(q.get("HIT") or q.get("writes") or q.get("w") or "")
        if "pair_hit" in s or any(str(a) in h or hex(a) in h for a in range(0x2076D8, 0x207710, 8)):
            seen.add(tuple(t))
            g.write(json.dumps(dict(name=f"{pathlib.Path(s).name}:{i}", tail=t)) + "\n")
print("known", len(seen))
