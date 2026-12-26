"""S-04: put a tail in front of the unchanged rest of the best run: polls 2250 to q from the tail, everything else from the run.
    python scripts/aw_join.py <hit json> <q> <out.json> [rest movie]"""
import json
import sys
src, q, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
rest = json.load(open(sys.argv[4] if len(sys.argv) > 4 else "runs/final/saveflag_run_v2_checked.json"))
e, t = list(rest["input"]), json.load(open(src))["tail"]
for i, v in enumerate(t):
    if 2250 + i <= q:
        e[2249 + i] = v
d = {k: v for k, v in rest.items() if k not in ("input", "note")}
d["note"] = f"S-04: polls 2250 to {q} from {src}, the rest from the earlier best run"
d["input"] = e
json.dump(d, open(out, "w"))
print(out, len(e), {k: v for k, v in d.items() if k != "input"})
