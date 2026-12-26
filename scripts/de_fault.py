"""S-13 (reads only): why do lists with the S-07 exit stop near VI 4998 when the CPU is interpreted?
    python scripts/de_fault.py <list.json> <switch vi> <cpu recompiler 0|1> <rsp recompiler 0|1>      rr up to the switch, then the given pair; vk DLL (old sound lengths)"""
from de_lib import *
n64.DLL = ROOT / "external/n64headless_vk/libn64.dll"; m = N64(); e = movie(sys.argv[1]); m.movie(e + [0] * 4000)
while m.vi < int(sys.argv[2]): m.frame()
m.recompiler(cpu=sys.argv[3] == "1", rsp=sys.argv[4] == "1"); m.dma_log(True); FT = sym("__osFaultedThread"); last, since = m.u32(T), m.vi; der = None; c0 = None
inv = sorted((v, k) for k, v in n64.symbols().items() if 0x80200000 <= v < 0x80400000)
def nm(a): return next((f"{k}+{a - v:x}" for v, k in reversed(inv) if v <= a), hex(a))
while m.vi < 5200 and m.vi - since < 45:
    m.frame(); t = m.u32(T); der = der or (m.vi if any(x[4] for x in m.dma_log(True)) else None)
    if t != last: last, since = t, m.vi
    if m.s16(LV) != 18: c0 = c0 or (m.vi, m.s16(LV))
    f = m.u32(FT)
    if f: break
print(sys.argv[1:], "derail", der, "left VCUtM", c0, "at", m.vi, "stops" if m.vi - since >= 45 else "alive", "fault", hex(f))
if f:
    ctx = f + 0x20; r = lambda o: m.u32(ctx + o)
    print("   pc", nm(r(0x11C - 0x20)), "cause", hex(r(0x120 - 0x20)), "badvaddr", hex(r(0x124 - 0x20)), "ra", nm(r(0x104 - 0x20)), "fpcsr", hex(m.u32(f + 0x12C)), "Mario", [m.f32(G + a) for a in (0x3C, 0x40, 0x44, 0x4C, 0x54)], "action", hex(m.u32(G + 12)), "floor", hex(m.u32(G + 0x68)))
