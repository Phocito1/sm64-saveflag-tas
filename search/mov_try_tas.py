"""Feed the published JP movie's Castle Grounds inputs to our US state and print where Mario goes. Guide only.

    python search/mov_try_tas.py <base> <first video frame> <last> [every] [printfrom]
A is masked off in the first two entries (in the JP movie that press falls inside the cutscene).
"""
import sys
from mov_common import *

name, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
every = int(sys.argv[4]) if len(sys.argv) > 4 else 1
pfrom = int(sys.argv[5]) if len(sys.argv) > 5 else 0
t = base(name)
inp = tas_inputs()
last = None
for k, i in enumerate(range(a, b, 2)):
    e = inp[i]
    if k < 2:
        e = (e[0] & ~A, e[1], e[2])
    t.step(*e)
    q = St(t)
    if i >= pfrom and (k % every == 0 or q.act != last):
        print(i, f"{e[0]:04x} {e[1]:4d} {e[2]:4d} L{q.lev} {q.act:08x} ({q.pos[0]:.0f},{q.pos[1]:.0f},{q.pos[2]:.0f}) "
              f"spd {q.spd:.1f} vy {q.vy:.0f} yaw {q.yaw} iy {q.intyaw} fl {q.floorh:.0f}", flush=True)
    last = q.act
