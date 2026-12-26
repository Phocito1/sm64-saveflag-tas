"""Offline. Print what the RSP held at each natural long read (imm_capture.py) and the DMAs that followed.

    python scripts/imm_show.py <caps dir> [max dma]
"""
import glob
import json
import pathlib
import sys

n = int(sys.argv[2]) if len(sys.argv) > 2 else 6
for p in sorted(glob.glob(sys.argv[1] + "/*.json")):
    j = json.load(open(p))
    print("==", j["name"], "frozen", j["frozen"], "vi", j["vi"], "dma kept", len(j["dma"]))
    for c in j["caps"]:
        r, d = c["regs"], bytes.fromhex(c["dmem"])
        nz = [a for a in range(0, 4096, 16) if any(d[a:a + 16])]
        print("  cap", c["n"], "task", c["task"], "vi", c["vi"], "poll", c["poll"], "pc", hex(c["pc"]),
              "regs", " ".join(f"{i}:{v:x}" for i, v in enumerate(r) if v))
        print("     nonzero dmem lines", len(nz), " ".join(f"{a:03x}" for a in nz[:24]), "table", d[0x10:0x30].hex(), "hdr", d[0xFC0:0x1000].hex())
        k = [x for x in j["dma"] if x[8] == c["task"]]
        i = next((i for i, x in enumerate(k) if x[5] == 255), len(k))
        for x in k[max(0, i - 2):i + n]:
            print("     %d %s ram %06x sp %04x len %03x cnt %d skip %03x pc %03x" % (x[0], "W" if x[1] else "R", x[2], x[3], x[4], x[5], x[6], x[7]))
        print("     dmas after", len(k) - i, "vi range", {x[0] for x in k})
