"""S-05: turn a chain of su_chain2.py into a head for the planners. python scripts/su_base.py <chains.json> <index> <out.json>
Replays the input from power-on (input only) and finds the last landing frame after which Mario stays where he is and the speed is still small; there the free speed tuning starts."""
import json
import struct
import sys
import su_patch  # noqa: F401
import su_lib
from su_blj import FIRST, show
from tas import Tas, MARIO
from n64 import sym

q = json.load(open(su_lib.ROOT / sys.argv[1]))[int(sys.argv[2])]
e = su_lib.head()[:FIRST] + q["input"]
t, rows = Tas(), []
cam = lambda: t.m.u32(sym("gCamera"))
for i, v in enumerate(e):
    t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
    if i >= FIRST:
        rows.append(dict(poll=len(t.log), act=t.action, v=t.speed, pos=t.pos, yaw=t.yaw, fl=t.m.f32(MARIO + 0x70), b=v >> 16,
                         cam=[t.m.f32(cam() + 0x10 + 4 * k) for k in range(3)], vi=t.m.vi))
        if i % 6 == 0:
            print(show(t), "cam", [round(c) for c in rows[-1]["cam"]], "vi", t.m.vi)
end = rows[-1]
i = next(i for i, r in enumerate(rows) if not r["b"] & 0x8000 and r["act"] == 0x479 and r["v"] < -250 and all(abs(s["pos"][0] - r["pos"][0]) + abs(s["pos"][2] - r["pos"][2]) < .01 for s in rows[i:]))
r = rows[i]
d = dict(note="S-05: new headset menu, movie until poll 2183, own long jump chain; input only from power-on", polls=r["poll"], base=r["poll"] - su_lib.SHIFT, v0=r["v"], start=[r["pos"][0], r["pos"][2]],
         yaw0=r["yaw"], height0=r["fl"], cam=[end["cam"][0], end["cam"][2]], chain={k: v for k, v in q.items() if k != "input"}, input=[f"{v:08x}" for v in e[:r["poll"]]])
json.dump(d, open(su_lib.ROOT / sys.argv[3], "w"))
print({k: v for k, v in d.items() if k != "input"})
