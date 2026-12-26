"""Offline. How often do natural pictures (real RDP, input-only derails) contain the pixels that the list or code route needs?

    python scripts/imm_pixels.py <x.ram> [more]
For every list end E in 0x1d0c28-0x1d47d8 (step 8) the row R = E + 0x1fd808 of framebuffer 1 is taken as DMEM, as the real long read does.
"""
import collections
import math
import pathlib
import sys

import numpy as np

SETS = {"SAVEBUFF entry (250-254)": [0x250, 0x254], "SETBUFF handler start (area 2f4..)": None,
        "loader any address (008)": [0x008], "loader own pixel bank C-F (00c)": [0x00C],
        "loader depth/low (010-038)": list(range(0x10, 0x3C, 4)), "list reload (070 078 080-088)": [0x070, 0x078, 0x080, 0x084, 0x088]}


def handlers():
    root = pathlib.Path(__file__).resolve().parents[1]
    d = (root / "external/sm64/build/us/rsp/audio_data.bin").read_bytes()
    return [int.from_bytes(d[0x10 + 2 * i:0x12 + 2 * i], "big") & 0xFFF for i in range(16)]


H = handlers()
print("handlers", [hex(h) for h in H])
SETS["SETBUFF handler start (area 2f4..)"] = [H[8]]
SETS["DMEMMOVE handler start"] = [H[10]]
SETS["SPNOOP or clean return"] = [H[0]]
rows = 0
first, table = collections.Counter(), collections.Counter()
bank, pair33, tgt, addr21 = 0, 0, collections.Counter(), collections.Counter()
ptr = collections.Counter()
alpha0 = tot = 0
for p in sys.argv[1:]:
    ram = pathlib.Path(p).read_bytes()
    fb = np.frombuffer(ram[0x3B5000:0x3DA800], ">u2").astype(np.int64)
    alpha0 += int((fb & 1 == 0).sum()); tot += len(fb)
    tgt.update((fb & 0xFFC).tolist())
    a, b = fb[0::2], fb[1::2]
    addr21["pairs"] += len(a)
    addr21["pair = xx33 B250-7"] += int(((a & 0xFF == 0x33) & (b & 0xFFF8 == 0xB250)).sum())
    addr21["first = xx33"] += int((a & 0xFF == 0x33).sum())
    addr21["second = B250-7"] += int((b & 0xFFF8 == 0xB250).sum())
    addr21["below 4 MB"] += int((a & 0xFF < 0x40).sum())
    big = np.frombuffer(ram, ">u2").astype(np.int64)
    for e in range(0x1D0C28, 0x1D47D8, 8):
        r = (e + 0x1FD808) // 2
        op = big[r] >> 8 & 0x7F
        t = big[r + (0xC90 >> 1):r + (0xC90 >> 1) + 128] & 0xFFC
        rows += 1
        for k, v in SETS.items():
            if int(t[op]) in v:
                first[k] += 1
            if np.isin(t, v).any():
                table[k] += 1
print("pictures", len(sys.argv) - 1, "rows", rows, "pixels with alpha 0: %.4f" % (alpha0 / tot))
for k in SETS:
    v = SETS[k]
    n = sum(tgt[x] for x in v)
    f = lambda q: "%.3g (2^%.1f)" % (q, math.log2(q)) if q else "0"
    print(f"{k:40s} pixels {f(n / tot):18s} first command {f(first[k] / rows):18s} somewhere in the 128 entries {f(table[k] / rows)}")
print(dict(addr21))
