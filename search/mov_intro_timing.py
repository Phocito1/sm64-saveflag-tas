"""Print when each stage of the US intro cutscene starts in a recorded movie (game frame, video frame)."""
import sys
from mov_common import *

t = Tas()
last = None
for v in Tas.load_movie(ROOT / f"runs/{sys.argv[1]}.json"):
    t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
    m = t.m
    if t.level != 16:
        continue
    k = (t.action, m.u32(MARIO + 0x1C), m.u8(m.u32(sym("gCamera")) + 0x30) if m.u32(sym("gCamera")) else 0,
         m.u16(sym("gDialogID")))
    if k != last:
        c = m.u32(sym("gCamera"))
        print(f"f{len(t.log)} vi{m.vi} in {v:08x} act {k[0]:08x} arg {k[1]} cutscene {k[2]} dialog {k[3]} "
              f"camyaw {m.s16(c + 2) if c else 0}", flush=True)
        last = k
