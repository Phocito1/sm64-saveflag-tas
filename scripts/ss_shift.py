"""S-11, RESEARCH ONLY (forced byte, L2): v3's fight input after the new entry, by shift. python scripts/ss_shift.py"""
import sys, time
from ss_enter import *
CTL = 4393                                   # poll in v3 where Mario gets control
def bowser(m):
    P = sym("gObjectPool"); BEH = 0x80000000 | (m.u32(sym("sSegmentTable") + 0x13 * 4) + (sym("bhvBowser") & 0xFFFFFF))
    for i in range(240):
        a = P + i * 0x260
        if m.s16(a + 0x74) and m.u32(a + 0x20C) == BEH: return a
    return None
def hp(m, b): return m.u32(b + 0x184)          # oHealth (rawData 0x3F * 4 + 0x88)
if __name__ == "__main__":
    m, st = opened(); p0 = m.polls
    base = e[:p0] + SEL + [0] * 100
    m.load(st); m.movie(base + [pad(A) if i % 2 else pad(B) for i in range(3000)])
    while not (m.polls > 2500 and m.u32(G + 12) == 0xc400201): m.frame()
    c = m.polls; print("control at VI", m.vi, "poll", c)
    pre = base + [pad(A) if i % 2 else pad(B) for i in range(3000)]
    b = bowser(m); print("bowser", hex(b), [hex(m.u32(b + 0x88 + 4 * k)) for k in range(0x50)])
    sh = m.vi
    m.load(st); m.movie(pre); m.frame(sh - 20 - m.vi); near = m.save()
    for d in range(-6, 7):
        m.load(near); q = pre[:c - 6] + [0] * 6; q = q[:c + d]
        m.movie(q + e[CTL:] + [0] * 500); t = time.time(); L = []; last = None; h = None
        while m.polls < c + 1000:
            m.frame(); a = m.u32(G + 12); x = m.u32(b + 0x184)
            if a != last and a in (0x390, 0x392, 0x1909) or x != h: L.append((m.vi, m.polls - c, hex(a), x))
            last, h = a, x
            if a == 0x1909 or m.s16(LV) != 34: break
        print(d, L, "secs", round(time.time() - t, 1), flush=True)
