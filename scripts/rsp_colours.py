"""How often do saved pictures (PNG made by rsp_vk.png from 16-bit framebuffers) contain the pixel values the six-pixel write needs?
The lowest pixel bit is taken as 1, as in nearly all pixels seen.

    python scripts/rsp_colours.py <png> [png ...]
"""
import sys
import zlib

import numpy as np

INV = {v * 255 // 31: v for v in range(32)}


def load(path):
    d = open(path, "rb").read()
    w = int.from_bytes(d[16:20], "big")
    h = int.from_bytes(d[20:24], "big")
    i = d.index(b"IDAT")
    raw = zlib.decompress(d[i + 4:i + 4 + int.from_bytes(d[i - 4:i], "big")])
    a = np.frombuffer(raw, np.uint8).reshape(h, 1 + w * 3)[:, 1:].reshape(h, w, 3)
    five = np.vectorize(INV.get)(a).astype(np.uint32)
    return five[..., 0] << 11 | five[..., 1] << 6 | five[..., 2] << 1 | 1


NEED = {"handler ae8-b14": lambda v: ((v & 0xFFC) >= 0xAE8) & ((v & 0xFFC) <= 0xB14),
        "address high xx33": lambda v: v & 0xFF == 0x33,
        "address low b251-b257": lambda v: (v & 0xFFF8) == 0xB250,
        "data 0017/0015": lambda v: (v == 0x17) | (v == 0x15),
        "timer < 8000": lambda v: v < 0x8000}


def report(pics):
    tot = {k: [0, 0] for k in NEED}
    best = (0, None)
    n = 0
    for name, v in pics:
        n += v.size
        f = v.ravel()
        c = {k: g(f) for k, g in NEED.items()}
        for k in c:
            tot[k][0] += int(c[k].sum())
            tot[k][1] += bool(c[k].any())
        # x: position of DMEM f90. The handler sits 64 + op pixels after it, op from the command pixel 1544 pixels before it
        i = np.arange(1544, f.size - 200)
        op = f[i - 1544] >> 8 & 0x7F
        s = (c["handler ae8-b14"][i + 64 + op].astype(int) + c["address high xx33"][i + 32] + c["address low b251-b257"][i + 33]
             + c["data 0017/0015"][i + 1])
        if s.max() > best[0]:
            best = (int(s.max()), name, int(i[s.argmax()]) // 320, int((s == s.max()).sum()))
    print("pictures", len(pics), "pixels", n)
    for k, (a, b) in tot.items():
        print(f"  {k:24s} {a} pixels ({a / n:.2e}), in {b} pictures")
    print("  most of the four hard conditions met at once, at any position on screen:", best)


if __name__ == "__main__":
    report([(p, load(p)) for p in sys.argv[1:]])
