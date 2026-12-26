"""S-02: play a full input list from power-on (input only), print one line per poll in a window and dump states at given polls. States are for building (L2).
    python scripts/rs_trace.py <base | movie.json | hit json with tail> <from poll> <to poll> <out txt> [state poll:name ...]"""
import sys
from route_lib import *

src, a, b, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
st = {int(s.split(":")[0]): s.split(":")[1] for s in sys.argv[5:]}
if src == "base":
    mv = m64lib.headset()
else:
    d = json.load(open(src))
    mv = [int(v, 16) for v in d["input"]] if "input" in d else m64lib.headset()[:2249] + [int(v, 16) for v in d["tail"]] + [R << 16] * 900
p = Play(); m = p.m
m.movie(mv)
f = open(out, "w")
last = -1; idle = 0
while m.polls < b:
    m.frame()
    if m.polls == last:
        idle += 1
        if idle > 9000: print("stall", p.info(), file=f); break
        continue
    if idle > 60: print("stood still", idle, file=f)
    idle = 0
    last = m.polls
    if a <= last:
        print(last, f"{mv[last-1] if last <= len(mv) else 0:08x}", p.info(), "arg %x st %x tm %x" % (m.u32(M + 0x1C), m.u16(M + 0x18), m.u16(M + 0x1A)), "water", m.s16(M + 0x76), file=f, flush=True)
    if last in st:
        p.log = mv[:last]
        p.dump(st[last])
