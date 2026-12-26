"""RESEARCH ONLY (forced warp). Exact end of the VCUtM stale model crash.

    python scripts/stale_hang.py [movie] [extra_vis_in_castle_grounds] [pad_during_warp hex buttons]
Prints the command that never returns, DMEM around the jump table entry it uses, the RSP instruction loop, CPU PC and
thread state, and a hash of every command the stale lists fed to the RSP (to compare between runs)."""
import collections
import hashlib
import sys

from stale_lib import *

movie = sys.argv[1] if len(sys.argv) > 1 else "castle_stereo"
extra = int(sys.argv[2]) if len(sys.argv) > 2 else 0
pre = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0
m = castle(movie, extra)
stale = m.u32(TABLE + 4 * 0x37)
m.pad(pre, 0, 70 if pre else 0)
m.frame(40)
print("before warp:", m.f32(sym("gMarioStates") + 0x3C), m.f32(sym("gMarioStates") + 0x40), m.f32(sym("gMarioStates") + 0x44))
enter(m)
while m.s16(sym("gCurrLevelNum")) == 16:
    prev = m.save()
    m.frame()
m.load(prev)
m.pad(2)
for _ in range(60):  # stop on the drawn frame, before the RSP gets it
    if m.u32(sym("gCurrentArea")) and m.s16(sym("gCurrLevelNum")) == 18:
        break
    prev = m.save()
    m.frame()
m.load(prev)
m.recompiler(cpu=True, rsp=False)
hot, cmds, loop = [False], [], collections.deque(maxlen=60)
KEY = {0xC768, 0xC728, 0xC6E8, 0xC6A8, 0xC670}


def rsp(pc, ins):
    if hot[0]:
        loop.append((pc, ins))
    if pc != 0x9C:
        return
    w0, w1 = m.rsp_reg(25), m.rsp_reg(24)
    if w0 >> 24 == 6 and w1 >> 24 == 7 and w1 & 0xFFFFFF in KEY and w0 == 0x06000000:
        hot[0] = True
        cmds.append(("DL", w1))
    elif hot[0]:
        cmds.append((w0, w1))


m.on_rsp(rsp)
for i in range(30):
    t = m.u32(sym("gGlobalTimer"))
    m.frame()
print("vi", m.vi, "timer", m.u32(sym("gGlobalTimer")), "rsp halted", m.rsp_reg(33), "stale", hex(stale))
print("commands after the first stale DL:", len(cmds), "sha1", hashlib.sha1(repr(cmds).encode()).hexdigest())
if cmds:
    print("first", [hex(x) if isinstance(x, int) else x for x in cmds[0]], "last", [hex(x) for x in cmds[-1]])
    d, im = m.rsp_mem()
    op = cmds[-1][0] >> 24
    slot = 0xC4 + 2 * op
    print(f"last opcode {op:02x} uses table entry DMEM {slot:03x} = {int.from_bytes(d[slot:slot + 2], 'big'):04x}")
    print("DMEM 0c0..160"); print(hexdump(d[0xC0:0x160], 0xC0))
    print("loop", " ".join(f"{pc:03x}" for pc, _ in loop))
    print("RSP ra", hex(m.rsp_reg(31)), "r2", hex(m.rsp_reg(2)))
print("CPU pc", hex(m.reg(32) & 0xFFFFFFFF), "sp", hex(m.reg(29) & 0xFFFFFFFF))
for n in ("__osRunningThread", "__osFaultedThread"):
    p = m.u32(sym(n))
    print(n, hex(p), "id", m.u32(p + 0x14) if p >= 0x80000000 else None)
