"""Skeptic review of S-11: is the picture of stage 25 the picture that the real credits end on? Pixel compare of PNGs written by verify/yr_play.py."""
import struct, zlib, collections
def rd(p):
    b = open(p, "rb").read(); w, h = struct.unpack(">II", b[16:24]); i = 8; d = b""
    while i < len(b):
        n = struct.unpack(">I", b[i:i + 4])[0]; t = b[i + 4:i + 8]
        if t == b"IDAT": d += b[i + 8:i + 8 + n]
        i += 12 + n
    r = zlib.decompress(d); return w, h, [r[y * (w * 3 + 1) + 1:(y + 1) * (w * 3 + 1)] for y in range(h)]
P = "runs/yr_review/pic/"
a = rd(P + "v3_rr_until25_end.png")
for n in ("s11_end1_rr_a_end", "s11_end1_rr_a_level25_plus400", "s11_dir1_rr_a_end", "s11_dir1_rr_a_level25_plus400"):
    b = rd(P + n + ".png"); assert a[:2] == b[:2]
    diff = [(x, y) for y in range(a[1]) for x in range(a[0]) if a[2][y][3 * x:3 * x + 3] != b[2][y][3 * x:3 * x + 3]]
    print(n, "size", a[:2], "different pixels", len(diff), "of", a[0] * a[1], "above line 180:", sum(y < 180 for x, y in diff), "box", (min(x for x, y in diff), min(y for x, y in diff), max(x for x, y in diff), max(y for x, y in diff)) if diff else None)
# the video output adds noise (dither), so also: mean difference per colour value, and share of pixels off by more than 24, lines 25 to 180 (above the debug text that the junk write turned on)
for n in ("v3_rr_until25_lvl16_28233", "s11_end1_rr_a_end", "s11_end1_rr_a_level25_plus400", "s11_dir1_rr_a_end"):
    b = rd(P + n + ".png"); s = c = big = 0
    if a[:2] != b[:2]: print(n, "other size"); continue
    for y in range(25, 180):
        for x in range(a[0]):
            d = [abs(a[2][y][3 * x + i] - b[2][y][3 * x + i]) for i in range(3)]; s += sum(d); c += 3; big += max(d) > 24
    print(n, "mean difference %.2f of 255" % (s / c), "pixels off by more than 24: %.2f %%" % (100 * big * 3 / c))
