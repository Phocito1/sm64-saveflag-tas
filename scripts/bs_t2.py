"""S-10, RESEARCH ONLY (forced write, L2): is a DMA write over code that already ran seen by the CPU? Recompiler against interpreter, 8 zero bytes at 0x24AF20 and 32 at 0x24AF18/0x24AF20/0x24AF08.
Also reads if the cache line of the target is resident (dma write into RDRAM only)."""
import pickle
from bs_lib import *
n64.DLL = ROOT / "external/n64headless/libn64.dll"
s, e = pickle.load(open(ROOT / "runs/bs/v3_5040.pkl", "rb"))
m = N64()
for cpu in (True, False):
    for how in ("dma", "bus"):
        for a, l in ((0x24AF20, 8), (0x24AF18, 32), (0x24AF20, 32), (0x24AF08, 32)):
            m.load(s); m.movie(e); m.recompiler(cpu, cpu)
            while m.vi < 5110: m.frame()
            p = rdram_ptr(m); force(m, a, bytes(l), how, p)
            sel = None; lv = []
            while m.vi < 5260:
                m.frame()
                if m.s16(LV) not in lv: lv.append(m.s16(LV))
                if m.s16(sym("gCurrSaveFileNum")) == 4 and sel is None: sel = m.vi
            print("cpu", "recompiler" if cpu else "interpreter", how, hex(a), l, "stage select at VI", sel, "levels", lv, "timer", m.u32(T), flush=True)
