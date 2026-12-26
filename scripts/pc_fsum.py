"""S-20: summary of the force tests. python scripts/pc_fsum.py [detail target hex]"""
from pc_lib import *
c = collections.defaultdict(collections.Counter); rows = {}
for p in sorted(glob.glob(str(D / "force.*.jsonl"))):
    for l in open(p):
        if l.endswith("\n"):
            j = json.loads(l); rows[str((j["movie"], j["phase"], j["w"]))] = j
sg = lambda b: None if b is None else "0" if b == 0 else "+" if b < 128 else "-"
for j in rows.values():
    w = j["w"]; r = ("select" if j["select"] else "no select") + (" alive" if j["alive"] else " stops")
    if not isinstance(w, list): c[str(w), "", ""][r] += 1; continue
    a, b = shape(w[2]); k = hex(w[0]), a * b, f"audio {sg(j['aud'])} reset {sg(j['rst'])} debug {'0' if not j['dbg'] else '1'}"; c[k][r] += 1
    if len(sys.argv) > 1 and w[0] == int(sys.argv[1], 16): print(hex(w[1]), hex(w[2]), r, "aud", j["aud"], "rst", j["rst"], "dbg", j["dbg"], "seen", j["bytes"], "audio at end", j["audio"], "vi", j["vi"], "tasks", j["tasks"])
for k, v in sorted(c.items()): print(*k, dict(v))
