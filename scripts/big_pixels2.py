"""Read-only. Do real pictures contain the 8-byte payload `xxxx 0017 tttt xxxx` (or 0015), jump instructions, or words usable as pointers?

    python scripts/big_pixels2.py
Uses the RDRAM dumps only (exact pixels). The reachable part is lines 161 to 191 of framebuffer 1.
"""
import collections
import glob
import struct

from rsp_lib import RUNS

LO, HI = 0x3CE430, 0x3D1FE0 + 0x1000
for p in sorted(glob.glob(str(RUNS / "*_rdram.bin"))):
    ram = open(p, "rb").read()
    if len(ram) < 0x400000:
        continue
    print(p.split("\\")[-1])
    for name, a, b in (("rows", LO, HI), ("framebuffers", 0x38F800, 0x400000)):
        px = struct.unpack(f">{(b - a) // 2}H", ram[a:b])
        even = sum(1 for v in px if not v & 1)
        q17 = sum(1 for i in range(0, len(px) - 3, 4) if px[i + 1] == 0x17 and 0 < px[i + 2] < 0x8000)
        q15 = sum(1 for i in range(0, len(px) - 3, 4) if px[i + 1] == 0x15 and 0 < px[i + 2] < 0x8000)
        w = [(px[i], px[i + 1]) for i in range(0, len(px) - 1, 2)]
        ptr = sum(1 for h, l in w if 0x8000 <= h < 0x8040)
        ptr4 = sum(1 for h, l in w if 0x8000 <= h < 0x8040 and not l & 3)
        j = sum(1 for h, l in w if h >> 10 in (2, 3))
        jin = sum(1 for h, l in w if h >> 10 in (2, 3) and (0x080918 <= (h & 0x3FF) << 16 | l) and ((h & 0x3FF) << 16 | l) << 2 >= 0x246000 and ((h & 0x3FF) << 16 | l) << 2 < 0x334000)
        near = collections.Counter(v for v in px if v < 0x40)
        print(f"  {name:13s} pixels {len(px)} even {even} colours {len(set(px))} op17 blocks {q17} op15 blocks {q15} KSEG0 pointer words {ptr} aligned {ptr4} "
              f"j/jal words {j} into code {jin} darkest {near.most_common(8)}")
