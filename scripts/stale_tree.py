"""Print the whole stale tree under gLoadedGraphNodes[0x37], with the owner of each address. State: Castle Grounds and,
after a forced warp (RESEARCH ONLY), the first drawn VCUtM frame.   python scripts/stale_tree.py"""
from stale_lib import *

m = castle()
stale = m.u32(TABLE + 4 * 0x37)


def tree(a, depth=0, seen=None):
    seen = set() if seen is None else seen
    if a in seen or len(seen) > 60:
        return
    first = a
    while a not in seen:
        seen.add(a)
        t = m.u16(a)
        ext = m.read(a + 20, 12)
        print("  " + "  " * depth + f"{a:08x} {node(m, a)} | {ext.hex(' ', 4)}")
        ch = m.u32(a + 16)
        if ch:
            tree(ch, depth + 1, seen)
        a = m.u32(a + 8)
        if a == first:
            break


print("CASTLE GROUNDS")
tree(stale)
print("segments", {i: hex(m.u32(sym("sSegmentTable") + 4 * i)) for i in range(16)})
enter(m)
while not (m.s16(sym("gCurrLevelNum")) == 18 and m.u32(sym("gCurrentArea"))):
    m.frame()
print("VCUTM vi", m.vi, owner(m, stale))
tree(stale)
print("segments", {i: hex(m.u32(sym("sSegmentTable") + 4 * i)) for i in range(16)})
h = m.u32(sym("gDisplayListHeap"))
print("gDisplayListHeap", hex(h), "total", hex(m.u32(h)), "used", hex(m.u32(h + 4)), "free ptr", hex(m.u32(h + 12)),
      "bytes short of the stale node:", hex(stale - m.u32(h + 12)))
