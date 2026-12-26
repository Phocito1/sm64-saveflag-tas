"""Offline (no emulator). Natural pictures, every possible list end: what does the RSP do after the long read?

    python scripts/imm_rows.py <out.json> <workers> <paint: none|1|01|012> <x_0.ram> [more]
For each RDRAM dump of an input-only derail (imm_capture.py) the list end E runs over 0x1d0800-0x1d4800 in steps of 8. paint: these framebuffers are
made black first (0x0001). Vector instructions are skipped (scalar results of mfc2 are then wrong, marked vec).
"""
import collections
import json
import multiprocessing as mp
import pathlib
import sys

import rsp_sim
from rsp_sim import Sim

FB = 0x38F800


class VSim(Sim):
    """Step over vector instructions instead of stopping."""
    def go(self, pc, budget):
        self.vec = 0
        while budget > 0:
            why = self.run(pc)
            budget -= why[2] + 1
            if why[0] != "VEC":
                return why
            self.vec += 1
            pc = why[1] + 4 & 0xFFC
        return ("LIMIT", pc, 0)


def case(a):
    path, paint, lo, hi = a
    ram = bytearray(pathlib.Path(path).read_bytes())
    for c in paint:
        o = FB + int(c) * 0x25800
        ram[o:o + 0x25800] = b"\0\1" * (0x25800 // 2)
    j = json.load(open(path[:-6] + ".json"))["caps"][int(path[-5])]
    im = bytes.fromhex(j["imem"])
    dm = bytes.fromhex(j["dmem"])
    out = []
    for e in range(lo, hi, 8):
        regs = list(j["regs"])
        regs[2] = regs[28] = e
        s = VSim(ram, im, regs, 3000)
        s.d[:] = dm
        s.sp, s.dr = 0x380, e
        why = s.go(j["pc"], 6000)
        imem = [(x[1], x[2], x[3], x[4]) for x in s.dma if x[0] == "R" and x[2] & 0x1000][:2]
        lists = [(x[1], x[3], x[4]) for x in s.dma[1:] if x[0] == "R" and x[2] == 0x380][:4]
        writes = [(w[0], w[1], w[2], w[4][:8].hex()) for w in s.writes[:4]]
        rdp = [x[1:3] for x in s.dma if x[0] == "RDP"][:3]
        out.append((e, why[0], why[1], s.vec, imem, lists, writes, rdp, len(s.dma)))
    return path, out


if __name__ == "__main__":
    outp, n, paint, files = sys.argv[1], int(sys.argv[2]), sys.argv[3].replace("none", ""), sys.argv[4:]
    jobs = [(p, paint, lo, lo + 0x1000) for p in files for lo in range(0x1D0800, 0x1D4800, 0x1000)]
    res = collections.defaultdict(list)
    with mp.Pool(n) as pool:
        for p, o in pool.imap(case, jobs):
            res[pathlib.Path(p).stem] += o
    json.dump(res, open(outp, "w"))
    tot = collections.Counter()
    ia, la, wa = collections.Counter(), collections.Counter(), collections.Counter()
    for k, rows in res.items():
        for r in rows:
            tot["rows"] += 1
            tot["stop " + r[1]] += 1
            tot["vec"] += r[3] > 0
            if r[4]: tot["IMEM load"] += 1; ia[r[4][0][0]] += 1
            if r[5]:
                back = all(abs(q[0] - r[0]) < 0x4000 for q in r[5])
                tot["list again, after E" if back else "list from picture/other pointer"] += 1
                if not back:
                    for q in r[5]:
                        if abs(q[0] - r[0]) >= 0x4000: la[q[0], q[1] * (q[2] + 1)] += 1; break
            if r[6]:
                tot["write"] += 1
                a = r[6][0][0]
                tot["write below 4MB"] += a < 0x400000
                wa[a] += 1
            if r[7]: tot["RDP start/end"] += 1
    print(outp, dict(tot))
    print("IMEM sources", len(ia), [(hex(a), c) for a, c in ia.most_common(40)])
    print("list pointers", len(la), [(hex(a[0]), hex(a[1]), c) for a, c in la.most_common(30)])
    print("writes < 4 MB", [(hex(a), c) for a, c in wa.most_common(400) if a < 0x400000][:40])
