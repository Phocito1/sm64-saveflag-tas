"""RESEARCH ONLY (forced code write, L2). If one picture pair could be run by the CPU as `j target`, which targets start the ending?

    python scripts/big_jump.py <k> <n>    part k of n over all words of level_update.o; prints targets that reach the ending
A pixel pair 0x0809 0xLLLL is `j 0x8024xxxx..0x8027xxxx`. Pixels are odd, so only targets with address % 8 == 4 count.
The jump is written over the start of play_mode_normal in RDRAM (the instruction cache picks it up when the line is refilled).
Clean game otherwise: Castle Grounds, plain build. The most favourable case, no other memory is damaged.
"""
import sys

from pay_lib import *
from pay_targets import CR, W

k, n = int(sys.argv[1]), int(sys.argv[2])
m = castle(extra=60)
s = m.save()
ENTRY = sym("play_mode_normal")
lo, hi = 0x802495E0, 0x802495E0 + 0x2A10
assert ENTRY % 8 == 0 or ENTRY % 4 == 0
old = [m.u32(ENTRY + 4 * i) for i in range(2)]
print("entry", hex(ENTRY), [hex(v) for v in old])
hit, tally = [], {}
for i, t in enumerate(range(lo, hi, 4)):
    if i % n != k:
        continue
    m.load(s)
    raw32(m, ENTRY, 0x08000000 | (t & 0x0FFFFFFF) >> 2)
    raw32(m, ENTRY + 4, 0)
    r = "none"
    for _ in range(10):
        m.frame(3)
        if m.u32(CR) == sym("sCreditsSequence") or m.u32(M + 0xC) in (0x1918, 0x131A, 0x1909):
            r = "CREDITS"
            break
        if m.u16(0x8033B238) == 4 and m.u16(W) == 0xFFFF:
            r = "THE_END"
            break
    tally[r] = tally.get(r, 0) + 1
    if r != "none":
        # does it get further with the jump still in place?
        g = m.u32(sym("gGlobalTimer"))
        m.frame(120)
        o = obs(m)
        hit.append(t)
        print(r, hex(t), "odd half" if t % 8 == 4 else "even half", "timer +", o["gt"] - g, "lvl", o["lvl"], o["act"], "arg", o["arg"], "cred", o["cred"], flush=True)
print("RESULT part", k, "tally", tally, "usable with odd pixels", sum(1 for t in hit if t % 8 == 4))
