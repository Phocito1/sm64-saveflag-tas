from n64 import N64
from cor_syms import addr
import m64lib
c = N64(); c.movie(m64lib.load()); B = addr("sMainMenuButtons"); last = -1
for v in range(3000):
    c.frame(); p = c.polls
    if p >= 98 and p != last and p % 2 == 0:
        last = p; b0 = c.u32(B)
        print(p, "vi", v, "word before %08x" % c.u32(B - 4), "button0 %08x" % b0, "idx", c.s16(addr("sSelectedFileIndex")))
    if p > 140: break
