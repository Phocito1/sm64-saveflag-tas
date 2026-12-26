"""Compare RDRAM of BizHawk Ares64 (dumps of ext_review_bizhawk.cs) with our ares build, same input, same game frame, around the derail.
    python verify/ext_review_bhcmp.py <movie json> <dump prefix>      e.g. runs/tmp/bh/dump.txt"""
import glob
import json
import pathlib
import re
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import rsp_vk  # noqa: E402,F401
from n64 import N64, sym  # noqa: E402
e = [int(v, 16) for v in json.load(open(sys.argv[1]))["input"]]
BH = {}
T = sym("gGlobalTimer") & 0x3FFFFF
for f in glob.glob(sys.argv[2] + ".*.rdram"):
    BH[int(re.search(r"\.(\d+)\.rdram", f)[1])] = open(f, "rb").read()
m = N64()
m.movie(e)
while m.polls < 2305:
    m.frame()
ours = {}
while m.polls < 2313:
    m.frame()
    ours[m.vi] = m.rdram()
AREAS = {"framebuffer 0": (0x38F800, 0x25800), "framebuffer 1": (0x3B5000, 0x25800), "framebuffer 2": (0x3DA800, 0x25800), "audio heap 1C1000-201000": (0x1C1000, 0x40000),
         "save block": (0x207700, 0x38), "mario": (sym("gMarioStates") & 0x3FFFFF, 0xC4), "objects": (sym("gObjectPool") & 0x3FFFFF, 240 * 0x260)}
for vi, b in sorted(BH.items()):
    t = int.from_bytes(b[T:T + 4], "big")
    c = [(v, r) for v, r in ours.items() if int.from_bytes(r[T:T + 4], "big") == t]
    for v, r in c:
        print(f"BizHawk vi {vi} ours vi {v} timer {t}:", ", ".join(f"{k} {sum(x != y for x, y in zip(b[a:a + n], r[a:a + n]))}" for k, (a, n) in AREAS.items()))
