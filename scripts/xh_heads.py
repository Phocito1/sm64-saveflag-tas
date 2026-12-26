"""S-08: heads (state of the input at poll p0, where Mario stands still on the elevator with his speed) and exit plans from s07_plan3.exe. TOOLING: save states while building (L2).
    python scripts/xh_heads.py <chains.json> <index> <plan seconds> <seeds>      -> runs/xh/head_<index>.json (for su_patch2, SU_BASE), runs/xh/plans_<index>.jsonl"""
import json, subprocess, sys
import su_patch  # noqa: F401
import su_lib
from n64 import A, Z
from su_blj import start, s16
from s07_make import look, R
ROOT, FAR = su_lib.ROOT, 2302
src, ix, secs, seeds = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4])
tag = sys.argv[5] if len(sys.argv) > 5 else str(ix)
q = json.load(open(ROOT / src))[ix]
t = start()
s0, rows = t.save(), []
for v in q["input"]:
    t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
    rows.append((len(t.log), t.action, t.speed, t.pos, v >> 16))
k = next(k for k, r in enumerate(rows) if not r[4] & A and r[1] == 0x479 and r[2] < -250 and all(abs(s[3][0] - r[3][0]) + abs(s[3][2] - r[3][2]) < .01 for s in rows[k:]))
t.load(s0)
for v in q["input"][:k + 1]:
    t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
p0, l0, yaw, inp = len(t.log), look(t), t.yaw, list(t.log)
for i in range(1, 18):
    t.step(Z | (A if i % 2 else 0) | (R if i >= 12 else 0))
c = look(t)
x, z, v0 = rows[k][3][0], rows[k][3][2], rows[k][2]
su_lib.save(ROOT / f"runs/xh/head_{tag}.json", inp, name=f"xh{tag}", note="S-08: head of S-07 chain " + src + f" index {ix}; input only from power-on", base=p0 - su_lib.SHIFT, v0=v0, start=[x, z], yaw0=yaw,
            cam=[l0["lak"][0], l0["lak"][2]], height0=-774.0 - 10 * (2302 - p0))
print("p0", p0, l0, "camera", c["lak"], "v0", v0, "yaw", yaw, flush=True)
ps, out = [], {}
for s in range(1, seeds + 1):
    ps.append(subprocess.Popen([str(ROOT / "runs/s07/s07_plan3.exe"), str(ROOT / "runs/s07/tables.bin"), secs, str(1000 + s), repr(x), repr(z), str(yaw), repr(v0), str(p0), str(FAR), str(c["lak"][0]), str(c["lak"][2]), "10"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True))
for p in ps:
    o, e = p.communicate()
    print(e.strip().splitlines()[-1], flush=True)
    for l in o.splitlines():
        j = json.loads(l)
        if j["exit"]:
            out[str(j["signs"]) + str(j["dec"])] = j
open(ROOT / f"runs/xh/plans_{tag}.jsonl", "w").write("".join(json.dumps(j) + "\n" for j in out.values()))
W = sorted(j["w"] for j in out.values())
print("plans with exit", len(out), "speed", W[:1], W[-1:], flush=True)
