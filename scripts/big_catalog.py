"""Catalogue of every stray RSP write recorded so far (read-only, uses logs made by other scripts).

    python scripts/big_catalog.py
Sources: input-only searches (rsp_moat_a, rsp_moat_buttons, state loads used while searching), power-on replays (rsp_pictures/*.jsonl)
and forced positions (rsp_search). Prints writes by class, target and row count.
"""
import collections
import glob
import json

from rsp_lib import RUNS, symbolize

SETS = {"natural, search": ["rsp_moat_a.jsonl.*", "rsp_moat_buttons.jsonl.[0-9]"], "natural, power-on": ["rsp_pictures/*.jsonl"],
        "forced position": ["rsp_search.jsonl.*"]}
for name, pats in SETS.items():
    rows = []
    for p in pats:
        for f in glob.glob(str(RUNS / p)):
            for v in open(f):
                try:
                    rows.append(json.loads(v))
                except json.JSONDecodeError:
                    pass
    if not rows:
        continue
    keys = collections.Counter(k for r in rows for k in r)
    print("==", name, "runs", len(rows), "alive", sum(bool(r.get("alive")) for r in rows), "keys", list(keys)[:16])
    size, tgt, multi, handlers = collections.Counter(), collections.defaultdict(list), [], collections.Counter()
    for r in rows:
        for d in r.get("odd", r.get("tasks", [])):
            if not isinstance(d, dict):
                continue
            if d.get("handler"):
                handlers[d["handler"], d.get("cmd")] += 1
            for w in d.get("writes", []):
                a, sp, ln, cnt = w[:4]
                size[ln, cnt, "after list-end" if len(w) > 5 and w[5] else "before"] += 1
                if cnt > 1 or ln > 0x100:
                    multi.append((hex(a), hex(sp), hex(ln), cnt, w[4], d.get("handler"), r.get("alive")))
                if a < 0x400000:
                    tgt[a, ln * cnt].append(bool(r.get("alive")))
    print(" write shapes", size.most_common(20))
    print(" several rows or long:", len(multi), collections.Counter(multi).most_common(25))
    print(" distinct picture commands", len(handlers), "distinct handlers", len({h for h, _ in handlers}))
    print(" targets below 4 MB:", len(tgt))
    for (a, n), al in sorted(tgt.items(), key=lambda q: -len(q[1]))[:60]:
        print(f"   {len(al):5d} alive {sum(al):4d} {a:06x}+{n:x} {symbolize(a)}")
