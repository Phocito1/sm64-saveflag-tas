"""Read-only. Pixel statistics of framebuffer 1 lines 161 to 191 (the rows the list-end read can reach) in saved pictures.

    python scripts/big_pixels.py
Sources: RDRAM dumps in runs/*_rdram.bin and the PNGs written by rsp_poweron.py. The PNGs lost the lowest bit, so they are used for colours only.
"""
import collections
import glob
import struct
import zlib

from rsp_lib import RUNS

FB1, LO, HI = 0x3B5000, 0x3CE430, 0x3D1FE0 + 0x1000


def ranges(h):
    """What a pixel does as the handler of the first picture command (map from big_entries.py, read at 0x12 words)."""
    t = h & 0xFFC
    if 0x258 <= t <= 0x278: return "big write, clean end"
    if 0x1A8 <= t <= 0x1D0: return "big write, endless"
    if t in (0x250, 0x254): return "SAVEBUFF front door"
    return "other"


def png(path):
    raw = open(path, "rb").read()
    i, dat = 8, b""
    while i < len(raw):
        n, k = struct.unpack(">I4s", raw[i:i + 8])
        if k == b"IDAT":
            dat += raw[i + 8:i + 8 + n]
        i += 12 + n
    dat = zlib.decompress(dat)
    out = []
    for y in range(240):
        row = dat[y * 961 + 1:(y + 1) * 961]
        for x in range(320):
            r, g, b = (round(v * 31 / 255) for v in row[3 * x:3 * x + 3])
            out.append(r << 11 | g << 6 | b << 1 | 1)
    return out


if __name__ == "__main__":
    tot = collections.Counter()
    for p in sorted(glob.glob(str(RUNS / "*_rdram.bin"))):
        ram = open(p, "rb").read()
        for i, fb in enumerate((0x38F800, 0x3B5000, 0x3DA800)):
            px = struct.unpack(">76800H", ram[fb:fb + 0x25800])
            print(p.split("\\")[-1], "fb", i, "even pixels", sum(1 for v in px if not v & 1), "of 76800, zero", px.count(0), "0001", px.count(1), "colours", len(set(px)))
    pics = {}
    for p in sorted(glob.glob(str(RUNS / "rsp_pictures/*.png")) + glob.glob(str(RUNS / "rsp_nat_vk_*fb1.png"))):
        px = png(p)
        reg = px[(LO - FB1) // 2:(HI - FB1) // 2]
        pics[bytes(str(reg), "ascii")] = (p, px)
    print("distinct lower pictures", len(pics))
    jp = 0
    for p, px in pics.values():
        reg = px[(LO - FB1) // 2:(HI - FB1) // 2]
        c = collections.Counter(ranges(v) for v in reg)
        tot.update(c)
        pairs = [(reg[i], reg[i + 1]) for i in range(0, len(reg) - 1, 2)]
        j = [q for q in pairs if q[0] in (0x0809, 0x0C09)]
        jp += len(j)
        print(p.split("\\")[-1], "colours", len(set(reg)), dict(c), "pairs that read as j or jal 0x8024xxxx", len(j), j[:4])
    n = sum(tot.values())
    print("all", {k: f"{v / n:.5f}" for k, v in tot.items()}, "pixels", n, "random pixel would give", 9 * 64 / 65536, 10.5 * 64 / 65536)

