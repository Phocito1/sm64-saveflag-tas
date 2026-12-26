"""Offline (no emulator). For every handler address the picture command can name, what does the RSP do first?

    python scripts/imm_targets.py <capture.json> <out.txt>
Start: registers and IMEM of an input-only derail (imm_capture.py). DMEM = random "row", repeated with 6 fixed seeds, handler
entry forced. For each DMA the address is explained by the DMEM word it came from (row offset = DMEM address - 0x380), or as a constant.
"""
import collections
import json
import random
import sys

from rsp_sim import Sim

cap = json.load(open(sys.argv[1]))["caps"][0]
im = bytes.fromhex(cap["imem"])
f = open(sys.argv[2], "w")
RAM = bytes(random.Random(5).randrange(256) for _ in range(0x400000 >> 8)) * 256   # content does not matter, only the first DMAs do


def run(t, seed, op=None, limit=400, flat=None):
    rng = random.Random(seed)
    s = Sim(RAM, im, cap["regs"], limit)
    s.d[:] = bytes(rng.randrange(256) for _ in range(4096)) if flat is None else flat
    op = rng.randrange(0x80) if op is None else op
    s.d[0x380] = op | rng.randrange(2) << 7
    a = 0x10 + 2 * op
    s.d[a], s.d[a + 1] = (rng.randrange(16) << 4 | t >> 8), t & 0xFF
    before = bytes(s.d)
    r = s.r
    r[29], r[30] = 0x380, 0
    s.dma.clear()
    why = s.run(0x0E4)
    return before, s, why, op


def explain(vals, befores, ops, mask):
    """vals: one address per seed."""
    if len(set(vals)) == 1:
        return f"{vals[0]:x}"
    for off in range(0, 0x1000):
        if all(int.from_bytes((b + b)[off:off + 4], "big") & mask == v & mask for b, v in zip(befores, vals)):
            return f"word@{off:03x}(row+{off - 0x380 & 0xfff:03x})"
    for add in range(-0x40, 0x120, 1):
        if all(int.from_bytes((b + b)[add + 2 * o & 0xFFF:][:4], "big") & mask == v & mask for b, v, o in zip(befores, vals, ops)):
            return f"word@2*op+{add:x}"
        if all(((int.from_bytes((b + b)[add + 2 * o & 0xFFF:][:2], "big") ^ 0x8000) - 0x8000) & mask == v & mask for b, v, o in zip(befores, vals, ops)):
            return f"s16@2*op+{add:x}"
    return "mixed"


groups = collections.OrderedDict()
for t in range(0, 0x1000, 4):
    rs = [run(t, 100 * t + k) for k in range(6)]
    why = collections.Counter(r[2][0] + ("" if r[2][0] != "BREAK" else f"@{r[2][1]:x}") for r in rs)
    n = min(len(r[1].dma) for r in rs)
    parts = []
    for i in range(min(n, 4)):
        k = {(r[1].dma[i][0], r[1].dma[i][2], ) for r in rs}
        kind = "/".join(sorted({f"{a}{'I' if b & 0x1000 else 'D'}" for a, b in k})) if rs[0][1].dma[i][0] != "RDP" else "RDP"
        sp = explain([r[1].dma[i][2] for r in rs], [r[0] for r in rs], [r[3] for r in rs], 0xFF8)
        dr = explain([r[1].dma[i][1] for r in rs], [r[0] for r in rs], [r[3] for r in rs], 0xFFFFF8)
        ln = {r[1].dma[i][3] * (r[1].dma[i][4] + 1) for r in rs}
        parts.append(f"{kind} sp {sp} ram {dr} bytes {hex(next(iter(ln))) if len(ln) == 1 else 'var'}")
    key = (tuple(parts), tuple(sorted(why)))
    groups.setdefault(key, []).append(t)
for (parts, why), ts in groups.items():
    runs, a = [], ts[0]
    for x, y in zip(ts, ts[1:] + [None]):
        if y != x + 4:
            runs.append(f"{a:03x}-{x:03x}" if a != x else f"{a:03x}")
            a = y
    print(f"{len(ts):4d} targets [{' '.join(runs)[:200]}] stop {why}", file=f)
    for p in parts:
        print("        ", p, file=f)
print("groups", len(groups))
