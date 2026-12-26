"""RESEARCH ONLY (forced, L2). First look: replay, state size, neighbours of the targets, control run, warp-op write."""
import json
from pay_lib import *

with Timer():
    m = castle(extra=60)
print(obs(m))
s = m.save()
print("state bytes", len(s[1]))
for n in ("sCurrPlayMode", "sWarpDest", "D_80339EE0", "sDelayedWarpArg", "gHudDisplay", "gCurrCreditsEntry", "gCurrLevelNum"):
    a = sym(n) & ~7
    print(f"{n:20s} {sym(n):08x} block {a:08x} cpu {m.read(a, 16).hex()} rdram {rd(m, a, 16).hex()} resident {resident(m, a)}")
print("mario", m.read(M, 0x40).hex())
print("low", rd(m, 0, 0x40).hex())
print("CONTROL")
with Timer():
    trace(m, 1200, 2)
m.load(s)
print("WARP OP 0x17 timer 1, raw 8 bytes at 8033b250")
raw64(m, 0x8033B250, 0x0000001700010000)
with Timer():
    trace(m, 1200, 1)
