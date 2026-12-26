"""S-14: put a stored S-12 hit (runs/rf/hits.*.jsonl) in front of the route of saveflag_rf4 (only input lists are joined). python scripts/co_join.py h602_9 [...]  -> runs/co/cand_<name>.json"""
import json, sys
r = json.load(open("runs/library/saveflag_rf4.json")); e = r["input"]
for n in sys.argv[1:]:
    f, i = n[1:].split("_"); h = json.loads(open(f"runs/rf/hits.{f}.jsonl").readlines()[int(i)])
    t = [v if isinstance(v, str) else f"{v:08x}" for v in h["tail"]]
    d = dict(r, input=e[:2243] + t + e[2243 + len(t):], hit=n, route="runs/library/saveflag_rf4.json", note="S-14 candidate, input only from power-on")
    json.dump(d, open(f"runs/co/cand_{n}.json", "w")); print(n, len(d["input"]))
