"""S-13, RESEARCH ONLY (L2): sCurrPlayMode (0x8033B238) set to junk. update_level then returns a stack slot nobody set (level_update.c:1121-1147)."""
from de_lib import *
m, s, e = plain(5045); PM = 0x8033B238; seen = collections.Counter()
m.recompiler(False, True)
def hook(pc):
    if pc | 0x80000000 == 0x8024BA50: seen[hex(m.u32((m.reg(29) + 0x1C) & 0xFFFFFFFF))] += 1
m.on_cpu([0x8024BA50], hook)
for v in (0x1234, 0x9ABC, 6):
    for at in (0, 1, 7, 40, 80):
        m.load(s); m.movie(e + [0] * 3000); m.frame(at); seen.clear(); m.w16(PM, v); r = watch(m, 5300)
        print(hex(v), at, kind(r), r, dict(seen.most_common(6)), hex(m.u16(PM)), flush=True)
