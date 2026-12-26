"""Which blocks matching the warp payload does ordinary play create? Input only (random pad, fixed seed); nothing is forced.
Reads RDRAM every second VI and DMEM at the start and end of audio tasks.

    python scripts/pay_dyn.py <seed> <vis>      -> runs/pay_dyn_<seed>.json
"""
import json
import random
import re
import struct
import sys
from collections import Counter, defaultdict
from pay_lib import *

PAT = re.compile(rb"\x00[\x15\x17]")
REG = [(0x400, "zbuffer"), (0x25C00, "pool: level data, stacks of display lists"), (0x1C1000, "decompression heap"),
       (0x1CE000, "audio heap"), (0x200600, "stacks"), (0x207700, "save buffer"), (0x207D00, "gfx pools"),
       (0x226B80, "audio bss"), (0x246000, "code+data main"), (0x33A580, "main bss"), (0x33D488, "object pool"),
       (0x361000, "main bss 2"), (0x378800, "engine"), (0x38F800, "framebuffers"), (0x400000, "end")]


def region(a):
    return [n for s, n in REG if s <= a][-1] if a >= 0x400 else "vectors"


def scan(ram, base=0):
    for x in PAT.finditer(ram):
        a = x.start()
        if a % 8 == 2:
            t = ram[a + 2] << 8 | ram[a + 3]
            if 1 <= t <= 300:
                yield base + a - 2, bytes(ram[a - 2:a + 6])


def main(seed, vis):
    rng = random.Random(seed)
    m = castle(extra=60)
    static = dict(scan(m.rdram()))
    seen, frames, dmem = defaultdict(set), Counter(), Counter()
    ev = {sym("osSpTaskStartGo"): "start", sym("handle_sp_complete"): "end"}
    last = [0]

    def hook(pc):
        e = ev[pc | 0x80000000]
        if e == "start":
            last[0] = m.u32(m.reg(4) & 0xFFFFFFFF)
        if last[0] == 2:
            for a, b in scan(m.rsp_mem()[0]):
                dmem[e, a, b.hex()] += 1
    m.recompiler(cpu=False, rsp=True)
    m.on_cpu(list(ev), hook)
    n = 0
    for i in range(vis // 2):
        if i % 8 == 0:
            m.pad(rng.choice([0, 0, 0x8000, 0x2000, 0x4000, 0xA000, 0x02, 0x01]), rng.randint(-80, 80), rng.randint(-80, 80))
        m.frame(2)
        n += 1
        hit = set()
        for a, b in scan(m.rdram()):
            if static.get(a) != b:
                seen[region(a)].add((a, b.hex()))
                hit.add(region(a))
        frames.update(hit)
    out = dict(seed=seed, samples=n, static=len(static), regions={k: dict(frames=frames[k], distinct=len(v),
               shortest=sorted(v, key=lambda x: int(x[1][8:12], 16))[:6]) for k, v in seen.items()},
               dmem=[(*k, c) for k, c in dmem.most_common(12)], dmem_distinct=len(dmem), end=obs(m))
    json.dump(out, open(ROOT / f"runs/pay_dyn_{seed}.json", "w"))
    print("seed", seed, "samples", n, "static blocks", len(static), "| end", out["end"]["act"], "lvl", out["end"]["lvl"])
    for k, v in out["regions"].items():
        print(f"  {k:42s} in {v['frames']:3d} samples, {v['distinct']:4d} distinct, shortest timers:",
              " ".join(f"{a:06x}:{b}" for a, b in v["shortest"][:4]))
    print("  audio DMEM hits", len(dmem), out["dmem"][:6])


main(int(sys.argv[1]), int(sys.argv[2]))
