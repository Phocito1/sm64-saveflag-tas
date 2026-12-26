"""RESEARCH ONLY (L2: RDRAM written through KSEG1, which behaves like RSP DMA: caches keep their old lines). Upper bound for the CPU code route:
256 rows with an image that jumps to the ending from ANY entry (every 8 bytes: `j target` + `addiu at,zero,1`).

    python scripts/big_codeub.py <n> <seed> <target hex: 8024afdc | 8024b004> [moat]
Addresses uniform over those whose rows touch RDRAM. Plain build. "The End" = level script in the last loop of the ending script or level 25;
"credits" = gCurrCreditsEntry inside sCreditsSequence. A run counts only if the game timer still advances at the end.
"""
import collections
import ctypes
import random
import sys

from big_script import CUR, S, T, ending, m
from n64 import sym
from rsp_lib import symbolize

n, r, tgt = int(sys.argv[1]), random.Random(int(sys.argv[2])), int(sys.argv[3], 16)
W0, W1 = 0x08000000 | (tgt & 0x0FFFFFFF) >> 2, 0x24010001
w32, u32, SEQ = m.d.n64_w32, ctypes.c_uint32, sym("sCreditsSequence")
buf = [(u32(W0), u32(W1))][0]
C, first = collections.Counter(), collections.Counter()
if "spare" in sys.argv:       # only the 0.75 % of addresses that spare the scripts, the pool states, the script engine, threads and stacks
    import big_spare

    ok = big_spare.run("addresses", (big_spare.M if "moat" in sys.argv else big_spare.V) + big_spare.ENGINE)
    pool = r.sample(ok, n)
for i in range(n):
    A = pool[i] if 'spare' in sys.argv else r.randrange(0xE02000, 0x1400000) & 0xFFFFF8
    m.load(S)
    for q in range(256):
        a = A + 0x1FF8 * q & 0xFFFFFF
        for j in range(a, min(a + 0x1000, 0x400000), 8):
            w32(u32(0xA0000000 | j), buf[0]); w32(u32(0xA0000004 | j), buf[1])
    frozen, last = 0, None
    for v in range(200):
        m.frame(); t = m.u32(T); frozen, last = (frozen + 1 if t == last else 0), t
        if frozen > 25: break
    c, cr = m.u32(CUR), m.u32(sym("gCurrCreditsEntry"))
    at = m.read(c & ~3, 8).hex() if 0x80000000 <= c < 0x80400000 else "-"
    run = frozen < 25
    k = "THE END" if run and ending() else "CREDITS" if run and SEQ <= cr < SEQ + 0x200 else "alive" if run else "dead"
    C[k] += 1
    if k == "alive": first[hex(c), "framebuffers or wrapped" if A - 0x1000000 >= -0x200000 and A >= 0x1000000 + 0x38F800 or A < 0x1000000 else hex(A)] += 1
    if k in ("THE END", "CREDITS"): print(k, "A", hex(A), "last row", hex(A + 0x1FD808 & 0xFFFFFF), "timer", last, flush=True)
    if i % 50 == 49: print(i + 1, dict(C), flush=True)
print("RESULT", sys.argv[1:], dict(C), dict(first))



