"""S-04: per run, what the first and the second task started from. python scripts/aw_table.py <out.jsonl> [filter]"""
import json
import sys
for l in open(sys.argv[1]):
    r = json.loads(l)
    if len(sys.argv) > 2 and sys.argv[2] not in r["name"]:
        continue
    print(f"{r['name']:<16}", "stops", [b - a for a, b, *_ in r["stops"]], "alive" if r["alive"] else "STOPPED", "flags", r["flags"], "pos", r["pos"], "lvl", r["level"], "poll", r["poll"])
    for t in r["tasks"][:3]:
        print("    ", t["id"], "vi", t["vi"], "poll", t["poll"], "n", t["n"], "list", t.get("list"), "dmem", t.get("dmem"), "imem", t.get("imem"), "heap", t.get("heap"), "fb", t.get("fb"), "r", t["r"][:3], "last", t["last"][1:], "w", t["w"][:3])
