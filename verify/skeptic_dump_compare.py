"""Read-only: where in RDRAM does the DMEM content of the hung RSP come from?
    python verify/skeptic_dump_compare.py <log prefix>"""
import collections
import sys

dm = open(sys.argv[1] + ".dmem", "rb").read()
ram = open(sys.argv[1] + ".rdram", "rb").read()
hits = collections.Counter()
for a in range(0, 0x1000, 16):
    w = dm[a:a + 16]
    if len(set(w)) < 6:
        continue
    i = ram.find(w)
    while i >= 0:
        hits[(i - ((a - 0x380) & 0xFFF)) & 0xFFFFFF] += 1
        i = ram.find(w, i + 1)
print("candidate row starts R (DMEM[a] = RDRAM[R + ((a-0x380)&0xfff)]):", [(hex(r), n) for r, n in hits.most_common(5)])
R = hits.most_common(1)[0][0] if hits else 0
same = sum(dm[a] == ram[R + ((a - 0x380) & 0xFFF)] for a in range(0x1000))
print("bytes of DMEM equal to that row:", same, "of 4096; implied list end E = R - 0x1fd808 =", hex(R - 0x1FD808))
print("framebuffer 1 is 0x3b5000-0x3da7ff")
