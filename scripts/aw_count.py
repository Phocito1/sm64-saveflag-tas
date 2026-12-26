"""S-04: denominators of the power-on runs."""
import collections
import hashlib
import json
for f in ("runs/aw/r1.jsonl", "runs/aw/r4.jsonl"):
    R = [json.loads(l) for l in open(f)]
    q = [r for r in R if not r["name"].startswith("base")]
    d = [r for r in q if r["derail"]]
    w = [r for r in d if any(x[0] == "0x2076f0" for x in r["tasks"][0]["w"])]
    print(f, "single changes", len(q), "derailed", len(d), "kept the write", len(w), "kept list 1 exactly", sum(1 for r in w if r["tasks"][0]["list"][2] == R[0]["tasks"][0]["list"][2]))
    print("   second lists", collections.Counter(r["tasks"][1]["list"][2] for r in w), "second first-reads", collections.Counter(r["tasks"][1]["first"][1] + " n" + str(r["tasks"][1]["n"]) for r in w))
    print("   stand-still", collections.Counter(str([b - a for a, b, *_ in r["stops"]]) + ("" if r["alive"] else " still stopped %d" % r["still"]) for r in w))
    for p in range(2305, 2314):
        z = [r for r in q if r["name"].startswith(f"p{p}")]
        if z:
            print("  ", p, "tried", len(z), "no derail", [r["name"][6:] for r in z if not r["derail"]], "write lost", [r["name"][6:] for r in z if r["derail"] and r not in w], "list 1 differs, write kept", [r["name"][6:] for r in w if r in z and r["tasks"][0]["list"][2] != R[0]["tasks"][0]["list"][2]],
                  "list 2 differs", [r["name"][6:] for r in w if r in z and r["tasks"][1]["list"][2] != R[0]["tasks"][1]["list"][2]], "stopped for good", [r["name"][6:] for r in w if r in z and not r["alive"]])
print(hashlib.sha1(open("runs/saveflag_run_aw_1.json", "rb").read()).hexdigest())
