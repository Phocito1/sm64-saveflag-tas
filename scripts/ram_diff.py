"""Compare two RAM dumps that start at 0x80200000 and name the differing words by map symbol.
    python scripts/ram_diff.py a.bin b.bin [lo hi]"""
import bisect
import struct
import sys

from n64 import symbols

a, b = open(sys.argv[1], "rb").read(), open(sys.argv[2], "rb").read()
lo, hi = (int(x, 16) for x in sys.argv[3:5]) if len(sys.argv) > 4 else (0x80200000, 0x80200000 + len(a))
names = sorted((v, k) for k, v in symbols().items() if 0x80200000 <= v < 0x80400000)
keys = [v for v, _ in names]
for off in range(lo - 0x80200000, min(hi - 0x80200000, len(a)), 4):
    x, y = a[off:off + 4], b[off:off + 4]
    if x != y:
        addr = 0x80200000 + off
        i = bisect.bisect_right(keys, addr) - 1
        print(f"{addr:08x} {names[i][1]}+{addr - names[i][0]:x}: {x.hex()} {y.hex()}  "
              f"{struct.unpack('>f', x)[0]:.4g} {struct.unpack('>f', y)[0]:.4g}")
