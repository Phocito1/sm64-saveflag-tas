"""RESEARCH ONLY (forced warp, C-left held). Follow the display lists that the stale flag tree adds, on the RSP, live.
RSP runs in the interpreter: every command dispatched by Fast3D is logged with its source address.

    python scripts/stale_dl.py [max_print] [vis]"""
import collections
import sys

from stale_lib import *

cap = int(sys.argv[1]) if len(sys.argv) > 1 else 400
vis = int(sys.argv[2]) if len(sys.argv) > 2 else 12
F3D = {0x00: "SPNOOP", 0x01: "MTX", 0x03: "MOVEMEM", 0x04: "VTX", 0x06: "DL", 0xB2: "RDPHALF_CONT", 0xB3: "RDPHALF_2",
       0xB4: "RDPHALF_1", 0xB6: "CLRGEOM", 0xB7: "SETGEOM", 0xB8: "ENDDL", 0xB9: "OTHERMODE_L", 0xBA: "OTHERMODE_H",
       0xBB: "TEXTURE", 0xBC: "MOVEWORD", 0xBD: "POPMTX", 0xBE: "CULLDL", 0xBF: "TRI1"}
m = castle()
enter(m)
while m.s16(sym("gCurrLevelNum")) == 16:
    prev = m.save()
    m.frame()
m.load(prev)
m.pad(2)
stale = m.u32(TABLE + 4 * 0x37)
m.recompiler(cpu=False, rsp=True)
drawn = []


def cpu(pc):
    if pc == SP_IN_VIEW:
        cur[0] = m.reg(4) & 0xFFFFFFFF
    elif pc == 0x8027D91C and m.u32(cur[0] + 0x14) == stale and m.reg(2):
        drawn.append((cur[0], m.u32(sym("gGlobalTimer")), m.u32(sym("gDisplayListHead"))))


cur = [0]
m.on_cpu([SP_IN_VIEW, 0x8027D91C], cpu)
while not drawn:
    m.frame()
print("drawn", [(hex(a), t, hex(d)) for a, t, d in drawn], "vi", m.vi)
seg = [m.u32(sym("sSegmentTable") + 4 * i) for i in range(16)]
print("segments", [hex(s) for s in seg])
ram = m.rdram()
for off in (0x0700C768, 0x0700C728, 0x0700C6E8, 0x0700C6A8, 0x0700C670):
    a = seg[7] + (off & 0xFFFFFF)
    print("stale DL", hex(off), "->", hex(a), owner(m, a | 0x80000000))
    print(hexdump(ram[a:a + 0x40], a))
# now watch the RSP: a command is fetched with lw $25,0($27) lw $24,4($27) then dispatched at 0x04001000+0xA8..
D = open(ROOT / "external/sm64/build/us/rsp/fast3d.bin.sym").read()
addr = {l.split()[1]: int(l.split()[0], 16) for l in D.splitlines() if len(l.split()) == 2}
DISP = addr["dispatch_task"] & 0xFFF
print("dispatch_task at", hex(DISP))
m.recompiler(cpu=False, rsp=False)
n = [0]
src = {}
hot = [False]
hist = collections.Counter()


def rsp(pc, ins):
    if pc != DISP:
        return
    w0, w1 = m.rsp_reg(25), m.rsp_reg(24)
    n[0] += 1
    a = m.rsp_reg(26) - 8 if False else (m.rsp_reg(26) - m.rsp_reg(28)) & 0xFFFFFF
    here = a - 8
    op = w0 >> 24 & 0xFF
    inside = any(seg[7] + 0xC600 <= here < seg[7] + 0xC600 + 0x4000 for _ in (0,))
    if op == 6 and (w1 & 0xFFFFFFF0) >= 0x0700C600 and w1 >> 24 == 7 and (w1 & 0xFFFFFF) in (0xC768, 0xC728, 0xC6E8, 0xC6A8, 0xC670):
        hot[0] = True
        n.append(0)
    if hot[0]:
        n[-1] += 1
        hist[op] += 1
        if sum(n[1:]) < cap:
            print(f"  cmd {n[0]} dl {here:06x} {w0:08x} {w1:08x} {F3D.get(op, 'RDP' if op >= 0xC0 else '?')}"
                  f" stack {m.rsp_mem()[0][0x110 + (0x4A - 0x4A)]:02x}")


m.on_rsp(rsp)
m.dma_log(True)
for i in range(vis):
    m.frame()
    log = m.dma_log(True)
    odd = [e for e in log if e[0]]
    print(f"vi {m.vi} timer {m.u32(sym('gGlobalTimer'))} cmds {n[0]} rspPC {m.rsp_reg(32):03x} halted {m.rsp_reg(33)} "
          f"cpuPC {m.reg(32) & 0xFFFFFFFF:08x} rsp writes {len(odd)} "
          f"range {hex(min([e[1] for e in odd] or [0]))}..{hex(max([e[1] for e in odd] or [0]))}")
print("histogram after the first stale DL", [(hex(k), v) for k, v in hist.most_common(40)])
