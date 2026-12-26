"""INPUT ONLY from power-on, no writes, no states. Replay runs/stale_vcutm_crash.json (or the same movie with the extra
C-left removed: --clean) and record what the four stale objects do.

    python scripts/stale_replay.py [--clean]"""
import collections
import hashlib
import json
import sys

from stale_lib import *

j = json.loads((ROOT / "runs/stale_vcutm_crash.json").read_text())
e = [int(v, 16) for v in j["input"]]
if "--clean" in sys.argv:
    e = [v & ~(2 << 16) if i == 1858 else v for i, v in enumerate(e)]
m = N64()
m.movie(e)
while m.polls < 1856:
    m.frame()
print("vi", m.vi, "poll", m.polls, "level", m.s16(sym("gCurrLevelNum")), "slot", hex(m.u32(TABLE + 4 * 0x37)))
m.recompiler(cpu=False, rsp=False)
stale = m.u32(TABLE + 4 * 0x37)
cur, hits, hot, cmds, loop = [0], [], [False], [], collections.deque(maxlen=44)
heap = {}


def cpu(pc):
    if pc == SP_IN_VIEW:
        cur[0] = m.reg(4) & 0xFFFFFFFF
    elif pc == 0x8027D91C:
        o = cur[0]
        h = m.u32(sym("gDisplayListHeap"))
        g = m.u32(sym("gGlobalTimer"))
        heap[g] = (hex(h), max(m.u32(h + 4), heap.get(g, (0, 0))[1]))
        if m.u32(o + 0x14) == stale:
            hits.append((g, hex(o), m.f32(o + 0x20), [round(m.f32(o + 0x54 + 4 * i)) for i in range(3)], m.reg(2) & 1))


def rsp(pc, ins):
    if hot[0]:
        loop.append(pc)
    if pc == 0x9C:
        w0, w1 = m.rsp_reg(25), m.rsp_reg(24)
        if w0 == 0x06000000 and w1 in (0x0700C768, 0x0700C728, 0x0700C6E8, 0x0700C6A8, 0x0700C670) and m.s16(sym("gCurrLevelNum")) == 18:
            hot[0] = True
            cmds.append(("DL", w1))
        elif hot[0] and len(cmds) < 5000:
            cmds.append((w0, w1))


m.on_cpu([SP_IN_VIEW, 0x8027D91C], cpu)
m.on_rsp(rsp)
last, still = 0, 0
while still < 30 and m.polls < len(e):
    m.frame()
    t = m.u32(sym("gGlobalTimer"))
    still = still + 1 if t == last else 0
    last = t
print("end: vi", m.vi, "poll", m.polls, "timer", last, "level", m.s16(sym("gCurrLevelNum")), "HANG" if still >= 30 else "still running")
for h in hits:
    print("  stale object", h)
print("  display list heap (address, bytes used) per frame", dict(list(heap.items())[:4]), "stale node at", hex(stale))
print("  RSP commands after the first stale list", len(cmds), "sha1", hashlib.sha1(repr(cmds).encode()).hexdigest())
if cmds:
    print("  last", [hex(x) for x in cmds[-1]], "loop", " ".join(f"{p:03x}" for p in loop), "DMEM[142]",
          m.rsp_mem()[0][0x142:0x144].hex())
    print("  RDP opcodes among them", [(hex(a), hex(b)) for a, b in cmds if isinstance(a, int) and a >> 30 == 3])
