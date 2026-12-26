"""N-06: why does the game stop after a hit? From power-on.  python scripts/pair_freeze.py <hit.json> <log>"""
import json, sys
import rsp_vk  # noqa: F401
import m64lib
from n64 import N64, sym
from pair_verify import entries
e = entries(json.load(open(sys.argv[1]))["tail"], "headset"); m = N64(); out = open(sys.argv[2], "w"); m.movie(e + [0x00100000] * 600)
while m.polls < len(e) - 8: m.frame()
m.dma_log(True); T = sym("gGlobalTimer"); im0 = None; seen = None; ti = 0
cur, st = sym("gActiveSPTask"), 0
for _ in range(80):
    m.frame()
    log = m.dma_log(True); mm = m.rsp_mem() if callable(m.rsp_mem) else m.rsp_mem; dmem, imem = mm if isinstance(mm, tuple) else (mm[:4096], mm[4096:])
    a = m.u32(cur)
    print("vi", m.vi, "poll", m.polls, "timer", m.u32(T), "rsp tasks", m.rsp_tasks, "pc", hex(m.rsp_reg(32)), "halted", m.rsp_reg(33), "active task", hex(a), "type", m.u32(a) if a >> 28 == 8 else None, "state", m.u32(a + 0x48) if a >> 28 == 8 else None,
          "dmas", len(log), "tasks in log", sorted({x[7] for x in log}), "odd", [[hex(q) for q in x[:5]] + [x[7]] for x in log if x[4]][:4], "last", [hex(q) for q in log[-1][:5]] if log else None, file=out)
th = m.u32(sym("__osFaultedThread")); print("faulted thread", hex(th), file=out)
for label, t in (("faulted", th), ("game loop", sym("gGameLoopThread")), ("sound", sym("gSoundThread")), ("main", sym("gMainThread"))):
    if t: print(label, "state", hex(m.u16(t + 0x10)), "flags", hex(m.u16(t + 0x12)), "pc", hex(m.u32(t + 0x11C)), "ra", hex(m.u32(t + 0x104)), "cause", hex(m.u32(t + 0x120)), "bad", hex(m.u32(t + 0x124)), file=out)
pc = m.rsp_reg(32) & 0xFFF
print("imem around pc", imem[max(0, pc - 32):pc + 32].hex(" ", 4), file=out)
