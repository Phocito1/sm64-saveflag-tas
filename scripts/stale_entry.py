"""RESEARCH ONLY (forced warp). Enter VCUtM from Castle Grounds and log what gLoadedGraphNodes[0x37] aims at.

    python scripts/stale_entry.py [model_hex]
"""
import sys

from stale_lib import *

mid = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x37
m = castle()
slot = TABLE + 4 * mid
stale = m.u32(slot)
print("castle grounds: level", m.s16(sym("gCurrLevelNum")), "model", hex(mid), "->", hex(stale), owner(m, stale))
print(" ", node(m, stale))
print(" blocks", [(hex(a), hex(n)) for a, n in blocks(m)])
enter(m)
last = None
for i in range(400):
    m.frame()
    t = m.u32(sym("gGlobalTimer"))
    if t == last:
        continue
    last = t
    lv = m.s16(sym("gCurrLevelNum"))
    if lv == 18:
        print(f"vi{m.vi} timer {t} lvl {lv} area {m.u32(sym('gCurrentArea')):08x} slot {m.u32(slot):08x} {owner(m, stale)}")
        print(hexdump(m.read(stale - 16, 0x40), stale - 16))
        if m.u32(sym("gCurrentArea")):
            n = globals().setdefault("seen", [0])
            n[0] += 1
            if n[0] == 1:
                print(" blocks", [(hex(a), hex(s)) for a, s in blocks(m)])
            if n[0] > 6:
                break
print("pc", hex(m.reg(32) & 0xFFFFFFFF))
