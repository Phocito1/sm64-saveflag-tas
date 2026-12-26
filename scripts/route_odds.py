import random, sys
sys.path.insert(0, r"C:\data\N64\scripts")
from route_lib import stars
for st in (0x2076f0, 0x2076f8, 0x207700, 0x207708):
    r = random.Random(7); N = 20000; c = dict(key=0, lt50=0, mid=0, ge70=0, dry=0, bit50=0, up=0, key1=0)
    for _ in range(N):
        f, n = stars(r.randbytes(32), st)
        if f & 0xA0:
            c["key"] += 1; c["lt50"] += n < 50; c["mid"] += 50 <= n < 70; c["ge70"] += n >= 70; c["dry"] += bool(f & 0x200); c["up"] += bool(f & 0x80); c["key1"] += bool(f & 0x50)
    print(hex(st), "key 2", c["key"] / N, {k: round(v / c["key"], 3) for k, v in c.items() if k not in ("key", "bit50")})
