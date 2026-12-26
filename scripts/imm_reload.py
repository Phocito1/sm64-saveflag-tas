"""Offline. Natural picture rows whose first command reloads the list pointer (handler 0x070, 0x078, 0x080-0x088): which pointer and size?

    python scripts/imm_reload.py <out.json> <x.ram> [more]
Row for every list end E in 0x1d0c28-0x1d47d8. r1 = 2 * opcode, pointer = word at r1 + 0x30, size = word at r1 + 0x34.
"""
import collections
import json
import pathlib
import sys

from rsp_lib import symbolize

REG = [(0, 0x400, "vectors"), (0x400, 0x25C00, "depth buffer"), (0x25C00, 0x5C000, "boot heap/decompression"), (0x5C000, 0x1C1000, "main pool"),
       (0x1C1000, 0x1CE000, "unzip"), (0x1CE000, 0x200000, "audio"), (0x200000, 0x207D00, "stacks, save"), (0x207D00, 0x226B90, "gfx pools"),
       (0x226B90, 0x246000, "gfx output"), (0x246000, 0x33B000, "code, data, bss"), (0x33B000, 0x33D488, "Mario, input"),
       (0x33D488, 0x367000, "object pool"), (0x367000, 0x378800, "bss end"), (0x378800, 0x38F800, "engine"), (0x38F800, 0x400000, "framebuffers")]
out, n, seen = [], 0, set()
c, neg, small = collections.Counter(), 0, 0
for p in sys.argv[2:]:
    ram = pathlib.Path(p).read_bytes()
    pic = hash(ram[0x3CE000:0x3D3000])
    if pic in seen:
        continue
    seen.add(pic)
    for e in range(0x1D0C28, 0x1D47D8, 8):
        r = e + 0x1FD808
        n += 1
        op = ram[r] & 0x7F
        w = lambda a: int.from_bytes(bytes(ram[r + (a + k - 0x380 & 0xFFF)] for k in range(4)), "big")
        t = w(0x10 + 2 * op) >> 16 & 0xFFC
        if t not in (0x070, 0x078, 0x080, 0x084, 0x088):
            continue
        ptr, size = w(0x30 + 2 * op) & 0xFFFFFF, w(0x34 + 2 * op)
        out.append(dict(cap=pathlib.Path(p).stem, e=e, op=op, target=t, ptr=ptr, size=size))
        neg += size >> 31
        small += 0 < size <= 0x20000
        c[next((k for lo, hi, k in REG if lo <= ptr < hi), "above 4 MB")] += 1
json.dump(out, open(sys.argv[1], "w"))
print("different pictures", len(seen), "rows", n, "reload rows", len(out), "size negative (one command, then stop)", neg, "size 1 to 0x20000", small)
print("pointer region", c.most_common())
q = collections.Counter((o["ptr"] & 0xFFFFF8) for o in out if o["ptr"] < 0x400000)
print("pointers below 4 MB", len(q), [(hex(a), symbolize(a), k) for a, k in q.most_common(25)])
