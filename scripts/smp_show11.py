"""Replay the captured tasks of runs/smp/vk11a.pkl in the offline RSP and show the sample-driven derail in detail."""
import pickle, zlib
from smp_lib import *
caps = pickle.loads((ROOT / "runs/smp/vk11a.pkl").read_bytes())
s = Sim()
for c in caps:
    ram = zlib.decompress(c["ram"])
    s.load(ram, c["dmem"], c["imem"]); s.run(0, 3000000)
    real = [tuple(x[:6]) for x in c["dma"]]
    mine = [tuple(x[:6]) for x in s.log]
    n = next((i for i, (a, b) in enumerate(zip(real, mine)) if a != b), min(len(real), len(mine)))
    print("task", c["task"] + 1, "list", [hex(v) for v in c["list"]], "real", len(real), "sim", len(mine), "same", n, s.why, hex(s.pc))
    for o in c["over"]: print("   oversized", o[0], f"{o[1]:08x} {o[2]:08x}")
    if c["task"] + 1 == 9420:
        a, l = c["list"]
        for k in range(100, 125): print("     list", k, "%08x %08x" % struct.unpack_from(">II", ram, a + 8 * k))
        for i, x in enumerate(s.cmds[104:150]): print("     cmd", i + 104, "%08x %08x -> %03x list %06x left %x" % (x[0], x[1], x[2] & 0xfff, x[3], x[4]))
        W = [d for d in s.log if d[0]]
        st = next(i for i, d in enumerate(s.log) if d[4])
        print("  writes after the overrun", sum(1 for d in s.log[st:] if d[0]), "distinct addresses", sorted({hex(d[1]) for d in s.log[st:] if d[0]}))
        for d in s.log[st:st + 40]: print("     dma", "W" if d[0] else "R", [hex(v) for v in d[1:6]], "ra", hex(d[6]), "cmd", d[7], d[8].hex() if d[0] else "")
        dm = s.dmem
