"""Skeptic review of S-03: which RDRAM changed around the BizHawk save-flag write. Reads the per-frame dumps of sp_bh.exe.
    python verify/sp_review_width.py <prefix of the .ram files>"""
import glob
import sys
fs = sorted(glob.glob(sys.argv[1] + ".*.ram"), key=lambda f: int(f.split(".")[-2]))
D = [(int(f.split(".")[-2]), open(f, "rb").read()) for f in fs]
for (v0, a), (v1, b) in zip(D, D[1:]):
    pages = [i for i in range(0, 0x400000, 0x100) if a[i:i + 0x100] != b[i:i + 0x100]]
    runs = []
    for p in pages:
        if runs and p == runs[-1][1]:
            runs[-1][1] = p + 0x100
        else:
            runs.append([p, p + 0x100])
    # 16-bit counting pattern (each halfword = one before + 2)
    n, best, i, spans = 0, None, 0, []
    while i < 0x400000 - 64:
        w = int.from_bytes(b[i:i + 2], "big")
        if w and all(int.from_bytes(b[i + 2 * k:i + 2 * k + 2], "big") == w + 2 * k & 0xFFFF for k in range(1, 8)) and a[i:i + 16] != b[i:i + 16]:
            s = i
            while i < 0x400000 - 4 and int.from_bytes(b[i + 2:i + 4], "big") == (int.from_bytes(b[i:i + 2], "big") + 2) & 0xFFFF:
                i += 2
            spans.append((hex(s), hex(i + 2)))
        else:
            i += 8 - i % 8
    print(f"vi {v0}->{v1}: {len(pages)} pages changed; ranges over 0x400 bytes:", [(hex(s), hex(e)) for s, e in runs if e - s > 0x400][:24], "| new counting spans", len(spans), spans[:10], "code", sum(p < 0x100000 + 0x246000 and p >= 0x246000 for p in pages))
