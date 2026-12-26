"""Offline. For every derailed audio task of runs/imm_tasks (input only, real pictures): the last dispatch before the RSP leaves its command
handlers, where that value came from in RDRAM, and the first microcode load after it.

    python scripts/imm_origin.py <dir>
"""
import collections
import glob
import pickle
import sys
import zlib

from rsp_lib import symbolize
from smp_lib import Sim

c0 = collections.Counter()
for p in sorted(glob.glob(sys.argv[1] + "/*.pkl")):
    for c in pickle.load(open(p, "rb")):
        s = Sim()
        ram = zlib.decompress(c["ram"])
        s.load(ram, c["dmem"], c["imem"])
        s.run(0, 3000000)
        end = "list-end read" if any(d[4] == 255 and d[2] == 0x380 and 0x1D0500 <= d[1] < 0x1D7000 for d in s.log) else \
            "bank fill" if any(not d[0] and d[4] >= 1 and d[2] == 0x7C0 and d[3] > 0x800 for d in s.log) else "small rows"
        im = [d for d in c["real"] if d[2] & 0x1000 and not d[0] and d[1] != 0x32C740]
        w0, w1, r2, r28, r30 = s.cmds[-1]
        fill = next((d for d in s.log if not d[0] and d[4] >= 1 and d[2] == 0x7C0), None)
        c0[end, s.why, "IMEM load" if im else "", "wild" if s.why != "BREAK" or s.pc != 0x140 else "normal end"] += 1
        print(c["name"], "vi", c["vi"], end, "| last command %08x %08x handler value %04x" % (w0, w1, r2 & 0xFFFF), "| stop", s.why, "%03x" % s.pc,
              "| fill", (hex(fill[1]), hex(fill[3] + 8), fill[4] + 1) if fill else None, "| IMEM from", [hex(d[1]) for d in im[:3]])
for k, v in c0.most_common():
    print(v, k)
