"""Read-only. Which pixels would work as level script commands? Counts over every saved picture (RDRAM dumps: exact; PNG: lowest bit lost, set to 1).
Needed at the current command: 13 ss FF FF (SET_REG -1) or 13 ss 00 19 (SET_REG 25), then type 02 (EXIT) ss bytes later."""
import collections, glob, struct, sys
from rsp_lib import RUNS
from big_pixels import png
LO, HI = (0x3CE430 - 0x3B5000) // 2, (0x3D1FE0 + 0x1000 - 0x3B5000) // 2
P = {}
for p in glob.glob(str(RUNS / "*_rdram.bin")) + glob.glob(str(RUNS / "imm_caps/*.ram")):
    r = open(p, "rb").read()
    for i, fb in enumerate((0x38F800, 0x3B5000, 0x3DA800)):
        P[struct.unpack(">76800H", r[fb:fb + 0x25800])] = p.split("\\")[-1] + f":{i}"
for p in glob.glob(str(RUNS / "rsp_pictures/*.png")) + glob.glob(str(RUNS / "**/*fb*.png"), recursive=True):
    try: P.setdefault(tuple(png(p)), "png " + p.split("\\")[-1])
    except Exception: pass
print("distinct pictures", len(P))
def pats(px, base):
    c = collections.Counter()
    for i in range(0, len(px) - 1, 2):
        a, b = px[i], px[i + 1]
        t = a >> 8
        c["words"] += 1
        c["valid type (hi byte <= 3c)"] += t <= 0x3C
        c["type 13"] += t == 0x13
        c["type 02"] += t == 2
        c["type 05 jump"] += t == 5
        c["arg ffff"] += b == 0xFFFF
        c["arg 0019"] += b == 0x19
        c["arg 0022/0021"] += b in (0x22, 0x21)
        c["pixel 0017"] += b == 0x17
        c["13xx + ffff/0019"] += t == 0x13 and b in (0xFFFF, 0x19)
        c["16-bit payload xxxx 0017 pos"] += i % 4 == 0 and b == 0x17 and i + 2 < len(px) and 0 < px[i + 2] < 0x8000
        c["j target pair"] += a in (0x0809, 0x0C09) and b in (0x2BF7, 0x2C01)
        c["pixel 0809/0c09"] += a in (0x0809, 0x0C09)
        c["low word kseg0 aligned"] += 0x8000 <= a < 0x8040 and b & 3 == 0
    return c
T, U = collections.Counter(), collections.Counter()
for px, n in P.items():
    T += pats(px[LO:HI], 0); U += pats(px, 0)
print("lines 161-191:", dict(T)); print("whole pictures:", dict(U))
allc = collections.Counter(v >> 8 for px in P for v in px[LO:HI])
print("hi bytes <= 3c in the rows", sorted((hex(k), v) for k, v in allc.items() if k <= 0x3C))
