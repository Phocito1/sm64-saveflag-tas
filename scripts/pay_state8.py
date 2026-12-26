"""RESEARCH ONLY (forced pan as in pan_sweep.py, L2). What do the derailed 0x20-byte writes to 0x000000 / 0x0008d0 contain,
i.e. would the same write at 0x8033B250 have been a payload? python scripts/pay_state8.py <first> <last>"""
import struct
import sys
from collections import Counter
from pay_lib import *

m = castle(extra=int(sys.argv[1]))
PANS = [-0.15, -0.35, -0.75, -1.55, -3.15, -5.05, -7.55, -10.05, -12.75]
got = Counter()
for w in range(int(sys.argv[1]), int(sys.argv[2]) + 1):
    s = m.save()
    for pan in PANS:
        m.load(s)
        m.recompiler(cpu=False, rsp=True)
        bits = struct.unpack(">I", struct.pack(">f", pan))[0]
        hits = [0]

        def hook(pc):
            if hits[0] < 4:
                hits[0] += 1
                m.set_reg(6, bits)
        m.on_cpu([sym("note_set_vel_pan_reverb")], hook)
        base = {a: rd(m, a, 0x20) for a in (0, 0x8D0)}
        for _ in range(16):
            m.frame()
            for a in base:
                v = rd(m, a, 0x20)
                if v != base[a]:
                    got[a, v.hex()] += 1
                    base[a] = v
    m.on_cpu([], None)
    m.load(s)
    m.frame()
print("distinct contents", len(got))
for (a, v), n in got.most_common(14):
    h = struct.unpack(">4H", bytes.fromhex(v[:16]))
    print(f"{n:3d}x at {a:#05x} {v}  payload-like: {h[1] in (0x15, 0x17) and 1 <= h[2] < 0x8000}")
print("payload-like total", sum(n for (a, v), n in got.items() if v[4:8] in ("0015", "0017") and 0 < int(v[8:12], 16) < 0x8000))
