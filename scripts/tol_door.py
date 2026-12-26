"""RESEARCH ONLY (forced RDRAM writes, L2). Do junk save flags open the way to Bowser in the Sky? The baseline movie walks through the lobby to the upstairs key
door at poll 5362. At poll 5200 the 0x20 bytes at a start address in the pool are replaced (picture-like and random junk); then the movie goes on.
Controls: untouched, and all flags cleared.

    python scripts/tol_door.py <out.txt>
"""
import sys

from tol_lib import *

out = open(sys.argv[1], "w")
R, pics = random.Random(8), rows()
m, e = N64(), m64lib.headset()
m.movie(e)
while m.polls < 5200:
    m.frame()
s = m.save()


def go(tag, w):
    m.load(s)
    m.movie(e)
    for a, b in w:
        for i in range(0, len(b), 4):
            m.w32(0xA0000000 | a + i, int.from_bytes(b[i:i + 4], "big"))
    fl, path, last, frozen, act = m.u32(SAVE + 8), [], None, 0, set()
    for v in range(900):
        m.frame()
        k = (m.s16(LV), m.s16(AREA))
        if not path or path[-1] != k:
            path.append(k)
        act.add(m.u32(M + 12))
        t = m.u32(T)
        frozen = frozen + 1 if t == last else 0
        last = t
        if frozen > 60:
            break
    key2 = bool(fl & 0xA0)
    print(tag, f"flags {fl:08x} key2 or upstairs bit {key2} ->", "DEAD" if frozen > 60 else "ok", path, "unlocking" if 0x132E in act else "", file=out, flush=True)
    return key2, (6, 2) in path


go("control", [])
go("flags cleared", [(0x207708, bytes(4))])
tab = {}
for a in (0x2076F0, 0x2076F8, 0x207700, 0x207708):
    for i in range(6):
        p = R.choice(pics)
        o = 2 * R.randrange((len(p) - 32) // 2)
        r = go(f"{a:06x} {'pic' if i % 2 else 'rand'}", [(a, p[o:o + 32] if i % 2 else R.randbytes(32))])
        tab[r] = tab.get(r, 0) + 1
print("(key2 bit, reached the upper floor): count", tab, file=out)
