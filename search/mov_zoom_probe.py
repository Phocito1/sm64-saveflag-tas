"""When does C-down pressed around the level load set the zoomed-out camera flag? (save states only for searching)"""
from mov_common import *

mv = Tas.load_movie(ROOT / "runs/castle_headset.json")
t = Tas()
play(t, mv[:205])
s = t.save()
F = sym("gCameraMovementFlags")
for btn, name in ((CD, "CD"), (CD | CL, "CD+CL")):
    for first in range(206, 240, 1):
        t.load(s)
        hist = []
        for i in range(205, 262):
            v = mv[i] | ((btn << 16) if first <= i < first + 200 else 0)
            t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
            fl = t.m.u16(F)
            if not hist or hist[-1][1] != fl:
                hist.append((i, fl))
        print(name, first, [(a, hex(b)) for a, b in hist], flush=True)
