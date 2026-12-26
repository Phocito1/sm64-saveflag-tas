"""RESEARCH ONLY (L2: RDRAM written). What if a pixel row covers the level script command that the game thread reads first in every game frame?

    python scripts/big_script.py control            hand-made commands: SET_REG -1 / 25 then EXIT
    python scripts/big_script.py types <reps>       every first byte 0..255 with random odd pixels behind it
    python scripts/big_script.py pics <n> <seed>    rows from real pictures (lines 161 to 191 of framebuffer 1), random 4-byte alignment
Most favourable case: plain build, VCUtM during the survivor movie before the derail, all other memory intact.
"""
import collections
import glob
import random
import struct
import sys

from n64 import N64, sym
from rsp_lib import RUNS, symbolize
from tas import Tas

CUR, REG, TABLE = 0x8038BE28, None, 0x8038B8B8
MOAT = "moat" in sys.argv        # Castle Grounds: input-only movie of the moat trigger, stopped shortly before it
e = Tas.load_movie(RUNS / ("trigger_natural.json" if MOAT else "rsp_survivor.json"))
m, P0 = N64(), 2400 if MOAT else 2230
m.movie(e[:P0 + 59] + [0x00100000] * 9000)
while m.polls < P0 + 10 + 59:
    m.frame()
S = m.save()
cmd = m.u32(CUR)
T = sym("gGlobalTimer")
KEEP = m.read(cmd, 16)
print("vi", m.vi, "level", m.s16(sym("gCurrLevelNum")), "command", hex(cmd), KEEP.hex())


def ending():
    """The level script is somewhere in level_ending_entry: SLEEP(60), SLEEP(120) or the last loop. The loop itself is reached only after about 370 VIs."""
    c = m.u32(CUR)
    at = m.read(c & ~3, 8).hex() if 0x80000000 <= c < 0x80400000 and c % 4 == 0 else "-"
    return at == "0304000105080000" or at[:8] in ("0304003c", "03040078")


def run(data, vis=90):
    m.load(S)
    data = data + bytes(-len(data) % 4)
    for i in range(0, len(data), 4):
        m.w32(0xA0000000 | (cmd & 0xFFFFFF) + i, int.from_bytes(data[i:i + 4], "big"))
        if m.u32(cmd + i) != int.from_bytes(data[i:i + 4], "big"):    # a resident clean line: change it too
            m.w32(cmd + i, int.from_bytes(data[i:i + 4], "big"))
    t0, frozen, last = m.u32(T), 0, None
    for _ in range(vis):
        m.frame()
        t = m.u32(T)
        frozen, last = (frozen + 1 if t == last else 0), t
        if frozen > 25:
            break
    c = m.u32(CUR)
    lvl = m.s16(sym("gCurrLevelNum"))
    seg = c - 0x80000000
    at = m.read(c & ~3, 8).hex() if 0 <= seg < 0x400000 else "-"
    end = ending() and frozen < 25
    return dict(ran=last - t0, frozen=frozen, cmd=hex(c), at=at, lvl=lvl, end=end, faulted=m.u32(sym("__osFaultedThread")) != 0,
                script=c != cmd and 0x80000000 <= c < 0x80400000)


if __name__ != "__main__":
    pass
elif sys.argv[1] == "control":
    for name, d in (("untouched", KEEP), ("1304ffff 0204", "1304ffff02040000"), ("13040019 0204", "1304001902040000"), ("1304fffe 0204", "1304fffe02040000"),
                    ("13040022 0204 bowser 3", "1304002202040000"), ("0204 only", "02040000"), ("odd size 1305ffff ..", "1305ffff000200000000"),
                    ("nop chain 3204 1304ffff 0204", "320400001304ffff02040000")):
        d = d if isinstance(d, bytes) else bytes.fromhex(d)
        print(name, run(d, 700))
elif sys.argv[1] == "sizes":      # only the first word of the command is replaced (13 ss arg), the rest of the real script stays
    for arg in (0xFFFF, 0x0019):
        good = []
        for ss in range(256):
            if run(bytes([0x13, ss, arg >> 8, arg & 0xFF]), 200)["end"]:
                good.append(hex(ss))
        print("arg", hex(arg), "sizes that reach The End", len(good), good, flush=True)
elif sys.argv[1] == "types":
    r, reps = random.Random(1), int(sys.argv[2])
    for t in range(256):
        fn = m.u32(TABLE + 4 * t)
        C = collections.Counter()
        for _ in range(reps):
            px = [t << 8 | r.getrandbits(8) | 1] + [r.getrandbits(16) | 1 for _ in range(127)]
            o = run(struct.pack(">128H", *px))
            C["END" if o["end"] else "faulted" if o["faulted"] else "hang" if o["frozen"] > 25 else "runs, script moved" if o["script"] else "runs"] += 1
        print(f"{t:02x} {fn:08x} {symbolize(fn) if 0x80000000 <= fn < 0x80400000 else '-'} {dict(C)}", flush=True)
else:
    n, r = int(sys.argv[2]), random.Random(int(sys.argv[3]))
    rows = []
    for p in glob.glob(str(RUNS / "*_rdram.bin")) + glob.glob(str(RUNS / "imm_caps/*_0.ram")):
        b = open(p, "rb").read()[0x3CE430:0x3D2FE0]
        if b not in rows:
            rows.append(b)
    C, seen = collections.Counter(), set()
    for i in range(n):
        while True:
            b = r.choice(rows)
            o = r.randrange(0, len(b) - 0x200, 4)
            d = b[o:o + 0x200]
            if d[:8] not in seen and d[0] <= 0x3C:      # larger first bytes are covered by the type sweep
                break
        seen.add(d[:8])
        q = run(d)
        k = "END" if q["end"] else "faulted" if q["faulted"] else "hang" if q["frozen"] > 25 else "runs, script moved" if q["script"] else "runs"
        C[k, d[0]] += 1
        if q["end"]:
            print("END", d[:32].hex(), q, flush=True)
    T2 = collections.Counter()
    for (k, _), v in C.items():
        T2[k] += v
    print("pictures", len(rows), "trials", n, dict(T2))
    print(sorted((hex(t), k, v) for (k, t), v in C.items()))





