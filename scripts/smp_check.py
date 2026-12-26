"""Compare the standalone RSP interpreter with ares, task by task, on an input-only movie (no memory writes).

    python scripts/smp_check.py <movie.json> <first poll incl. menu shift> <VIs> <out.txt>
Compares every RSP DMA (direction, addresses, length, rows) of each audio task until the first difference.
"""
import sys
from smp_lib import *
from n64 import N64, sym
from tas import Tas

movie, first, vis, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), open(sys.argv[4], "w")
m = N64()
e = Tas.load_movie(movie)
m.movie(e + [0x00100000] * 400)
while m.polls < first:
    m.frame()
m.dma_log(True)
caps = capture(m, vis, sym)
dma = m.dma_log(True)
s = Sim()
for c in caps:
    s.load(c["ram"], c["dmem"], c["imem"])
    s.run(0, 30000000)
    real = [d for d in dma if d[7] == c["task"] + 1 and d[6] < 0x1000]
    mine = [(d[0], d[1], d[2], d[3], d[4], d[5]) for d in s.log]
    n = next((i for i, (a, b) in enumerate(zip(real, mine)) if a[:6] != b), min(len(real), len(mine)))
    longs = sum(1 for d in real if d[4])
    print(f"vi {c['vi']} task {c['task'] + 1} list {c['list'][0]:08x}+{c['list'][1]:x} ares DMAs {len(real)} sim {len(mine)} same {n} long {longs} "
          f"sim stop {s.why} pc {s.pc:03x} instr {s.instr} cmds {len(s.cmds)}", file=out)
    if n < len(real) or n < len(mine):
        for i in range(max(0, n - 2), n + 3):
            print("    ares", [hex(v) for v in real[i][:7]] if i < len(real) else None, "sim", [hex(v) for v in mine[i]] if i < len(mine) else None, file=out)
out.close()
