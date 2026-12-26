"""Print a compact view of runs/pan_sweep.json (outcome per start frame and pan)."""
import collections
import json
import sys

rows = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "C:/data/N64/runs/pan_sweep.json"))
print("keys", list(rows[0]))
by = collections.defaultdict(list)
for r in rows:
    by[r["wait"]].append(r)
for w, rs in sorted(by.items()):
    ctl = [r for r in rs if r.get("control")][0]
    out = collections.Counter()
    for r in rs:
        if r.get("control"):
            continue
        out[(r["timer"], r["tasks"], r["halted"], r["pc"] if r["halted"] else "run", r["long_reads"], r["new_count"])] += 1
    print("wait", w, "control timer", ctl["timer"], "tasks", ctl["tasks"], "pc", ctl["pc"], "halted", ctl["halted"], "long", ctl["long_reads"])
    for k, n in out.most_common(8):
        print("   ", n, "timer %s tasks %s halted %s pc %s long %s new %s" % k)
dst = collections.Counter()
for r in rows:
    for x in r["new"]:
        dst[(hex(x[0]), hex(x[1]), hex(x[2]), x[3], x[4], hex(x[5]))] += 1
print("most common new writes (dram, sp, len, count, skip, pc)")
for k, n in dst.most_common(40):
    print("  ", n, k)
