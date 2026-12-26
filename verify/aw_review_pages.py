"""Skeptic: which 256-byte RAM blocks differ between the new run and v2 at the same polls (same game frame)? The new run also writes 32 bytes at 0x0d5248 and 0x072100."""
import bisect
import json
import sys
sys.path.insert(0, "scripts")
from n64 import symbols
S = sorted((a & 0xFFFFFF, n) for n, a in symbols().items() if a >> 24 == 0x80)
K = [a for a, _ in S]
a, b = (json.load(open(f"runs/aw_review/full_{n}.txt.pages.json")) for n in ("aw1", "v2"))
print("blocks of the two extra writes, segments: 0x05c000-0x1c1000 main pool")
for p in a:
    d = [i * 0x100 for i, (x, y) in enumerate(zip(a[p], b[p])) if x != y]
    seg = dict(low=0, pool=0, buffers=0, code_data=0, pictures=0)
    names = {}
    for z in d:
        k = "low" if z < 0x5C000 else "pool" if z < 0x1C1000 else "buffers" if z < 0x246000 else "code_data" if z < 0x38F800 else "pictures"
        seg[k] += 1
        if k in ("code_data", "buffers"):
            n = S[bisect.bisect_right(K, z + 0xFF) - 1][1]
            names[n] = names.get(n, 0) + 1
    print("poll", p, "different blocks", len(d), seg, "0xd5200", 0xD5200 in d, "0x72100", 0x72100 in d, "pool blocks", [hex(z) for z in d if 0x5C000 <= z < 0x1C1000][:12], "symbols", dict(sorted(names.items(), key=lambda x: -x[1])[:14]))
