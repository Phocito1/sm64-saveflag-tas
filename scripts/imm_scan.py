"""Offline. An RSP program that writes RDRAM needs one of these instructions. Where do such words exist in RDRAM at a natural trigger?
WR = mtc0 rt, SP_WR_LEN (0x408x1800), RDP = mtc0 rt, DPC_START/END/STATUS. bltz etc. not counted.

    python scripts/imm_scan.py <x.ram> [more.ram ...]
"""
import collections
import pathlib
import struct
import sys

from rsp_lib import symbolize

REG = [(0x400, 0x25C00, "depth"), (0x5C000, 0x1C1000, "pool"), (0x1C1000, 0x1CE000, "unzip"), (0x1CE000, 0x200000, "audio"),
       (0x200000, 0x207D00, "stacks+save"), (0x207D00, 0x226B90, "gfxpools"), (0x226B90, 0x246000, "gfx out"),
       (0x246000, 0x378800, "main code/data/bss"), (0x378800, 0x38F800, "engine"), (0x38F800, 0x400000, "framebuffers")]
for p in sys.argv[1:]:
    ram = pathlib.Path(p).read_bytes()
    w = struct.unpack(">%dI" % (len(ram) // 4), ram)
    found = collections.defaultdict(list)
    for i, v in enumerate(w):
        if v & 0xFFE00000 == 0x40800000:
            rd = v >> 11 & 31
            if rd in (3, 19): found["WR"].append(4 * i)
            elif rd in (8, 9, 11): found["RDP%d" % rd].append(4 * i)
            elif rd in (2, 18): found["RD"].append(4 * i)
    print(pathlib.Path(p).name)
    for k, a in sorted(found.items()):
        c = collections.Counter(next((n for lo, hi, n in REG if lo <= x < hi), "low") for x in a)
        print("  ", k, len(a), dict(c))
    for x in found["WR"][:40]:
        print("      WR at", hex(x), symbolize(x), " ".join(f"{q:08x}" for q in w[x // 4 - 4:x // 4 + 3]))
