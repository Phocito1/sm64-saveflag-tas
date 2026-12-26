"""RESEARCH ONLY (forced data, L2 at best). Design the sound buffer that makes the pan-release derail of task 9420 start the ending.

The command list of the captured task is edited so that TEMP (DMEM 0x5c0-0x7bf) is loaded from a scratch block instead of the note's own
samples; everything after that is the game's own list and the real microcode. Shows what the samples would have to be.
    python scripts/smp_design.py      writes runs/smp/design.json (pattern bytes, how many of them are fixed)
"""
import json, pickle, zlib
from smp_lib import *
caps = pickle.loads((ROOT / "runs/smp/vk11a.pkl").read_bytes())
c = [x for x in caps if x["task"] + 1 == 9420][0]
ram0 = zlib.decompress(c["ram"]); L, G, SCR = c["list"][0], 108, 0x3FF000
data = (ROOT / "external/sm64/build/us/rsp/audio_data.bin").read_bytes()
H = [int.from_bytes(data[0x10 + 2 * i:0x12 + 2 * i], "big") & 0xFFF for i in range(16)]
print("handlers", [hex(h) for h in H])
s = Sim()


def run(pat, stop=None):
    r = bytearray(ram0)
    struct.pack_into(">IIII", r, L + 8 * G, 0x08000000, 0x200, 0x04000000, SCR)
    if stop is not None: struct.pack_into(">II", r, c["list"][0], *struct.unpack_from(">II", ram0, L))
    r[SCR:SCR + 0x200] = pat
    s.load(bytes(r), c["dmem"], c["imem"])
    return s.run(0, stop or 3000000)


# where each DMEM byte comes from after the smear: run up to the dispatch after the DMEMMOVE by bisection on the instruction count
run(bytes(0x200)); lo, hi = 0, s.instr
while hi - lo > 1:
    mid = (lo + hi) // 2
    run(bytes(0x200), mid)
    if len(s.cmds) > G + 5: hi = mid
    else: lo = mid
stop = lo
maps = []
for f in (lambda i: i & 255, lambda i: i >> 8 & 255 | 0x40, lambda i: 0, lambda i: 255):
    run(bytes(f(i) for i in range(0x200)), stop); maps.append(s.dmem)
at = {a: (maps[0][a] | (maps[1][a] & 1) << 8) for a in range(4096) if maps[2][a] == 0 and maps[3][a] == 255}
x = s.regs[29]
print("commands so far", len(s.cmds), "next command at DMEM", hex(x), "left", hex(s.regs[30]), "DMEM bytes set by TEMP", len(at))
want = {}


def put(a, bs, why):
    ok = True
    for i, b in enumerate(bs):
        k = at.get(a + i & 0xFFF)
        if k is None:
            if maps[2][a + i & 0xFFF] != b: print("cannot set", hex(a + i), why); ok = False
        elif want.setdefault(k, b) != b: print("conflict at", hex(a + i), why); ok = False
    return ok


# 0x490 falls on the same TEMP bytes as table entry 13 and 0x494 on entry 15, so the command byte also has to be the high byte of a
# harmless handler (0x?118, a no-op), and another table entry holds the SAVEBUFF handler. Op 15 is not in this list.
off = x
for K in (0x11, 0x21, 0x31, 0x41, 0x51, 0x61, 0x71):
    want.clear()
    ok = all([put(0x10 + 2 * op, struct.pack(">H", (K << 8 if op == 13 else 0x1000) | H[0] & 0xFFF), f"table {op}") for op in range(14)])
    ok &= put(0x10 + 2 * K, struct.pack(">H", H[6]), "SAVEBUFF entry") & put(off, bytes([K]), "op") & put(off + 4, bytes.fromhex("0033b250"), "address")
    ok &= put(0x320, bytes(4), "segment 0") & put(0x364, bytes([0, 8]), "count")
    if ok: print("command byte", hex(K)); break
left = s.regs[30]
for k in range(8, left, 8): (at.get(off + k & 0xFFF) in want) or put(off + k, b"\0", f"later op {k}")
best = None
for S in range(0, 4096, 8):                       # source address of the data: 0x362 must hold it
    t = dict(want)
    ok = True
    for a, bs in ((0x362, struct.pack(">H", S)), (S + 2, b"\0\x17"), (S + 4, b"\0\1")):
        for i, b in enumerate(bs):
            k = at.get(a + i & 0xFFF)
            if k is None: ok &= maps[2][a + i & 0xFFF] == b
            elif t.setdefault(k, b) != b: ok = False
    if ok: best = (S, t); break
print("data source", best and hex(best[0]), "fixed bytes of TEMP", best and len(best[1]))
pat = bytearray(0x200)
for k, b in best[1].items(): pat[k] = b
print(run(bytes(pat)), "writes to the target", [(hex(d[1]), d[8][:8].hex()) for d in s.log if d[0] and d[1] >> 16 == 0x33], "target now", s.ram[0x33B238:0x33B258].hex())
print("stray writes", [(hex(d[1]), hex(d[3])) for d in s.log if d[0] and not 0x1CE000 <= d[1] < 0x200000][:10])
(ROOT / "runs/smp/design.json").write_text(json.dumps(dict(pattern=pat.hex(), fixed=sorted(best[1]), group=G)))
