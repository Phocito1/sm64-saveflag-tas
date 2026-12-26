"""S-05: all chains of su_chain2.py -> one head file each (see su_base.py). SEARCH TOOL: one save state of the input-only run at poll 2183 is used to replay them; heads are input lists.
    python scripts/su_bases.py <chains.json> <dir> <last done poll>"""
import json
import pathlib
import sys
import su_patch  # noqa: F401
import su_lib
from su_blj import FIRST, start
from tas import MARIO

out = su_lib.ROOT / sys.argv[2]
out.mkdir(parents=True, exist_ok=True)
t = start()
s0, h = t.save(), su_lib.head()[:FIRST]
for i, q in enumerate(json.load(open(su_lib.ROOT / sys.argv[1]))):
    if q["done"] > int(sys.argv[3]):
        continue
    t.load(s0)
    rows = []
    for v in q["input"]:
        t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
        rows.append(dict(poll=len(t.log), act=t.action, v=t.speed, pos=t.pos, yaw=t.yaw, fl=t.m.f32(MARIO + 0x70), b=v >> 16))
    k = next((k for k, r in enumerate(rows) if not r["b"] & 0x8000 and r["act"] == 0x479 and r["v"] < -250 and all(abs(s["pos"][0] - r["pos"][0]) + abs(s["pos"][2] - r["pos"][2]) < .01 for s in rows[k:])), None)
    if k is None or rows[k]["v"] < -40000:
        print(i, "never stands still in time", q["yaw"], q["done"])
        continue
    r = rows[k]
    d = dict(note="S-05: new headset menu, movie until poll 2183, own long jump chain; input only from power-on", polls=r["poll"], base=r["poll"] - su_lib.SHIFT, v0=r["v"], start=[r["pos"][0], r["pos"][2]],
             yaw0=r["yaw"], height0=r["fl"], cam=[r["pos"][0], r["pos"][2] + 300], done=q["done"], last=q["last"], input=[f"{v:08x}" for v in h + q["input"][:k + 1]])
    json.dump(d, open(out / f"{pathlib.Path(sys.argv[1]).stem}_{i}.json", "w"))
    print(i, {k: v for k, v in d.items() if k not in ("input", "note")}, flush=True)
