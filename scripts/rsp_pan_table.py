"""Static analysis (L1): out-of-bounds values of gHeadsetPanQuantization in the US ROM image and what the first overrun does.

    python scripts/rsp_pan_table.py [bufLen_hex]
"""
import sys

from n64 import ROOT, sym

rom = (ROOT / "external/sm64/build/us/sm64.us.z64").read_bytes()
base = sym("gHeadsetPanQuantization")
# main segment: ROM 0x1000 is loaded at 0x80246000
u16 = lambda a: int.from_bytes(rom[a - 0x80246000 + 0x1000:][:2], "big")
B = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x110


def classify(i):
    left, right = u16(base + 2 * i), u16(base + 2 * (9 - i))
    p = right or left
    s = (p + B) & 0xFFFF  # count of the RESAMPLE and the DMEMMOVE, first update (prevPanShift 0)
    if s >= 0x8000:
        c = "copy"      # RESAMPLE sees a negative count (one step), DMEMMOVE then copies `s` bytes around DMEM
    elif s < 0xBC0:
        c = "no wrap" if s < 0x9D0 else "tail"
    elif s < 0x1B00:
        c = "partial"   # reaches the dispatch table once, filter table maybe not twice
    else:
        c = "silent"    # wraps over the filter table (DMEM 0x0c0) and then writes zeros
    return left, right, p, s, c


if __name__ == "__main__":
    print("table check, in bounds:", [u16(base + 2 * i) for i in range(10)])
    count = {}
    for i in range(-1, -129, -1):
        l, r, p, s, c = classify(i)
        count.setdefault(c, []).append(i)
        if i >= -26:
            hi, lo = 132000 * (i / 10 - 0.5), 132000 * ((i - 1) / 10 - 0.5)
            print(f"index {i:4d} left {l:04x} right {r:04x} count {s:04x} {c:8s} camera-space x from {hi:.0f} to {lo:.0f} (|z| >= 22000)")
    for c, v in count.items():
        print(c, len(v), "of 128:", v)
