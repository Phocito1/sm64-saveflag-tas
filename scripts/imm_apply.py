"""RESEARCH ONLY (L2: RAM writes). Take a list pointer found by imm_brute.py, compute what the RSP would write, and put those bytes into the
running game of the surviving trigger (entry 11) one video frame after its first list-end read. Does the ending start?

    python scripts/imm_apply.py <cap@listend> <pointer hex> [<cap@listend> <pointer> ...]
"""
import pathlib
import sys

import rsp_vk  # noqa: F401
from imm_brute import CAPS, ROOT, state
from imm_survive import entries
from n64 import N64, sym
from rsp_sim import Sim


class W(Sim):
    def dma_write(self, sp, dram, ln):
        length, count, skip = (ln & 0xFF8) + 8, ln >> 12 & 0xFF, ln >> 20 & 0xFF8
        a, bank, o = dram & 0xFFFFF8, self.im if sp & 0x1000 else self.d, sp & 0xFF8
        for _ in range(count + 1):
            for i in range(0, length, 8):
                if a < 0x400000:
                    self.out[a] = bytes(bank[o:o + 8])
                a, o = a + 8, o + 8 & 0xFF8
            a += skip
        super().dma_write(sp, dram, ln)


m = N64()
e, first, _ = entries(11, False)
m.movie(e + [0x00100000] * 5000)
while m.vi < 5016:
    m.frame()
s0 = m.save()
G, CRED = sym("gGlobalTimer"), sym("gCurrCreditsEntry")
for cap, ptr in [(None, None)] + list(zip(sys.argv[1::2], (int(v, 16) for v in sys.argv[2::2]))):
    m.load(s0)
    out = {}
    if cap:
        q, r = state(cap, ROOT / "runs/imm_apply.state")
        s = W((CAPS / (cap.split("@")[0] + ".ram")).read_bytes(), bytes(q.im), r, 60000)
        s.d[:] = q.d
        s.out, a = out, 0x30 + r[1]
        for i in range(4):
            s.d[a + i & 0xFFF] = ptr >> 24 - 8 * i & 0xFF
        why = s.run(0x088)
        while why[0] == "VEC":
            why = s.run(why[1] + 4)
        print(cap, hex(ptr), "stop", why, "writes", [(hex(x[0]), hex(x[1]), x[2] + 1, hex(x[3])) for x in s.writes], "bytes", 8 * len(out))
        for a, b in out.items():
            m.w32(0xA0000000 | a, int.from_bytes(b[:4], "big"))
            m.w32(0xA0000000 | a + 4, int.from_bytes(b[4:], "big"))
    t0 = m.u32(G)
    m.frame(300)
    print("   ", cap or "control, nothing written", "timer", t0, "->", m.u32(G), "level", m.s16(sym("gCurrLevelNum")), "credits %08x" % m.u32(CRED),
          "faulted %x" % m.u32(sym("__osFaultedThread")), flush=True)
