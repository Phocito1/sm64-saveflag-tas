"""S-13, RESEARCH ONLY (L2): does the judge of de_sweep.py see the ending and the stage select? Known positives. Then what follows after the ending is reached by script_L2."""
import de_sweep as D
from de_lib import *
m, s, e = plain(D.FIRST); e += [0] * 3000
for name, a, v in (("control", None, 0), ("eval returns 1", 0x37E2B0, 0x24020001), ("debug byte", 0x32D58C, 0x01000000), ("level_cmd_loop_until always leaves", 0x37E814, 0), ("jump_if always", 0x37E894, 0), ("0x24AF20 beqz -> nop", 0x24AF28, 0)):
    m.load(s); m.movie(e)
    if a: print(name, "old word", hex(m.u32(0x80000000 | a))); m.w32(0xA0000000 | a, v)
    r = D.run(m); print(name, "->", r, "at", m.vi, flush=True)
    if name == "eval returns 1":
        for _ in range(12): m.frame(40); print("   ", m.vi, D.where(m), hex(m.u32(CMD)), "level", m.s16(LV), "timer", m.u32(T), flush=True)
