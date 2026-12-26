"""Offline (no emulator). If the picture row is black (pixel 0x0001, handler 0x000), the RSP reads the list again from 8 bytes later, one
byte count of 8 less, and the row it keeps moves down through memory. Where does that end?

    python scripts/imm_black.py <caps dir> <fill hex> <framebuffers, e.g. 1 or 012> [first_line last_line]
"""
import glob
import json
import pathlib
import sys

from rsp_lib import symbolize
from rsp_sim import Sim

d, fill, which = pathlib.Path(sys.argv[1]), bytes.fromhex(sys.argv[2]), [int(c) for c in sys.argv[3]]
lo, hi = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (0, 240)
for p in sorted(glob.glob(str(d / "*.json"))):
    for c in json.load(open(p))["caps"]:
        ram = bytearray(pathlib.Path(p[:-5] + f"_{c['n']}.ram").read_bytes())
        for b in which:
            a = 0x38F800 + b * 0x25800
            ram[a + lo * 640:a + hi * 640] = fill * ((hi - lo) * 640 // len(fill))
        s = Sim(ram, bytes.fromhex(c["imem"]), c["regs"], 60000)
        s.d[:] = bytes.fromhex(c["dmem"])
        s.sp, s.dr = c["regs"][1] & 0x1FF8, c["regs"][2] & 0xFFFFF8   # already written before the captured instruction
        why = s.run(c["pc"])
        lists = [x for x in s.dma if x[0] == "R" and x[2] == 0x380]
        rows = [x[1] + x[4] * (x[3] + x[5]) for x in lists]
        rest = [x for x in s.dma if not (x[0] == "R" and x[2] == 0x380)]
        print(pathlib.Path(p).stem, c["n"], "list end", hex(c["regs"][2]), "k1", hex(c["regs"][27]), "list reads", len(lists), "last rows", [hex(r) for r in rows[-3:]],
              "stop", why[0], hex(why[1]), "after", why[2], "last command", s.d[0x380:0x388].hex(),
              "other DMA", [(x[0], hex(x[1]), symbolize(x[1]) if x[1] < 0x400000 else "out", hex(x[2]), hex(x[3]), x[4]) for x in rest[:3]], len(rest))

