"""RESEARCH ONLY (reads a save-state-free replay; nothing is forced here). Search RDRAM (RSP view) and DMEM for aligned
8-byte blocks that already hold a useful payload value.

    python scripts/pay_ramsearch.py [vi_offset ...]
Pattern W: [any][0017 or 0015][1..300][any] for 0x8033B250. Pattern A: [any32][ending action] for gMarioStates+8.
"""
import struct
import sys
from collections import Counter
from pay_lib import *

OPS = (0x17, 0x15)
ACTS = {0x1909: "JUMBO", 0x1918: "END_PEACH", 0x131A: "END_WAVING"}
from n64 import symbols
SY = sorted((v & 0x7FFFFF, k) for k, v in symbols().items() if 0x80000000 <= v < 0x80400000)


def near(a):
    import bisect
    i = bisect.bisect_right(SY, (a, "~")) - 1
    return f"{SY[i][1]}+{a - SY[i][0]:x}"


def search(ram):
    out = []
    for a in range(0, len(ram), 8):
        h = struct.unpack_from(">4H", ram, a)
        if h[1] in OPS and 1 <= h[2] <= 300:
            out.append(("W", a, ram[a:a + 8].hex()))
        w = h[2] << 16 | h[3]
        if w in ACTS:
            out.append(("A", a, ram[a:a + 8].hex()))
    return out


if __name__ == "__main__":
    offs = [int(x) for x in sys.argv[1:]] or [30, 31, 60, 90]
    m = castle()
    seen = Counter()
    first = {}
    done = 0
    for o in offs:
        m.frame(o - done)
        done = o
        dm, _ = m.rsp_mem()
        for kind, a, v in search(m.rdram()):
            seen[kind, a, v] += 1
        for kind, a, v in search(dm):
            print("DMEM", kind, hex(a), v)
    W = [(a, v, n) for (k, a, v), n in seen.items() if k == "W"]
    A_ = [(a, v, n) for (k, a, v), n in seen.items() if k == "A"]
    print("samples", offs, "W blocks", len(W), "A blocks", len(A_))
    for a, v, n in sorted(W)[:80]:
        print(f"W {a:06x} {v} op {v[4:8]} timer {int(v[8:12], 16)} seen {n}/{len(offs)} {near(a)}")
    for a, v, n in sorted(A_)[:20]:
        print(f"A {a:06x} {v} seen {n}/{len(offs)} {near(a)}")
