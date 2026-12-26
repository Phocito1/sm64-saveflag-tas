"""S-04: which polls differ between the known inputs that write the flags, next to the outcome of the second task."""
import json
t = {json.loads(l)["name"]: json.loads(l)["tail"] for l in open("runs/aw/known.jsonl")}
r = {}
for l in open("runs/aw/known.out.0"):
    q = json.loads(l)
    r[q["name"]] = q
b = t["cand_key.json:0"]
for k, v in t.items():
    q = r.get(k, {})
    s = q.get("second") or {}
    d = [f"{2250 + i}:{a}>{c}" for i, (a, c) in enumerate(zip(b, v)) if a != c]
    print(k, len(v), q.get("flags"), s.get("read"), s.get("why"), s.get("hot"), "ends", q.get("ends"))
    print("     ", " ".join(d))
