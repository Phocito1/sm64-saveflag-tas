"""RESEARCH ONLY (L2: RDRAM written through KSEG1, which behaves like RSP DMA). Upper bound for the level script route: 256 rows with the
BEST possible image (every 8 bytes: 02040000 1304FFFF or 1304FFFF 02040000, whichever puts SET_REG -1 on the command) at random addresses.

    python scripts/big_layout.py <n> <seed> [moat]
Only addresses whose rows cover the current level script command and stay below 4 MB of damage as the hardware would do it. Plain build.
"""
import collections
import json
import random
import sys

from big_script import CUR, S, T, cmd, ending, m
from n64 import sym
from rsp_lib import RUNS, symbolize
import ctypes

n, r = int(sys.argv[1]), random.Random(int(sys.argv[2]))
CMD = cmd & 0xFFFFFF
w32 = m.d.n64_w32
good = (0x02040000, 0x1304FFFF) if CMD & 4 else (0x1304FFFF, 0x02040000)
C, out, hit = collections.Counter(), [], collections.Counter()
for i in range(n):
    o = r.randrange(0, 0x1000 - 8, 8) + (CMD & 4)
    k = r.randrange(0, 256)
    A = CMD - o - k * 0x1FF8
    m.load(S)
    for q in range(256):
        a = A + 0x1FF8 * q & 0xFFFFFF
        if a >= 0x400000: continue
        for j in range(0, 0x1000, 8):
            if a + j < 0x400000:
                w32(ctypes.c_uint32(0xA0000000 | a + j), ctypes.c_uint32(good[0])); w32(ctypes.c_uint32(0xA0000004 | a + j), ctypes.c_uint32(good[1]))
    if m.u32(cmd) != 0x1304FFFF: m.w32(cmd, 0x1304FFFF)
    t0, frozen, last = m.u32(T), 0, None
    for v in range(150):
        m.frame(); t = m.u32(T); frozen, last = (frozen + 1 if t == last else 0), t
        if frozen > 25: break
    c = m.u32(CUR)
    at = m.read(c & ~3, 8).hex() if 0x80000000 <= c < 0x80400000 else "-"
    end = ending() and frozen < 25
    C["END" if end else "dead" if frozen >= 25 else "alive"] += 1
    if i % 50 == 49: print(i + 1, dict(C), flush=True)
    if end: hit[k // 16 * 16, o // 256 * 256] += 1; print("END k", k, "o", hex(o), "A", hex(A & 0xFFFFFF), flush=True)
print("RESULT", "moat" if "moat" in sys.argv else "vcutm", n, dict(C), sorted(hit.items()))

