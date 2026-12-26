"""RESEARCH ONLY (forced sound position). Look at DMEM just before and just after the audio command that overruns.

    python scripts/rsp_overrun.py <wait> <x> [x ...]
"""
import sys

from rsp_lib import be32
from rsp_natural import Natural, pattern

wait, xs = int(sys.argv[1]), [float(v) for v in sys.argv[2:]]
n = Natural(wait)
m = n.m
NAMES = "SPNOOP ADPCM CLEARBUFF ENVMIXER LOADBUFF RESAMPLE SAVEBUFF SEGMENT SETBUFF SETVOL DMEMMOVE LOADADPCM MIXER INTERLEAVE POLEF SETLOOP".split()
s16 = lambda b: [(int.from_bytes(b[i:i + 2], "big") ^ 0x8000) - 0x8000 for i in range(0, len(b), 2)]
for x in xs:
    m.load(n.state)
    m.recompiler(cpu=False, rsp=False)
    n.hooks(x, frames=6)
    st = dict(prev=None, done=False, lines=[])

    def rsp(pc, ins):
        if pc != 0x10C or st["done"]:
            return
        d, _ = m.rsp_mem()
        w0, w1, tgt = m.rsp_reg(26), m.rsp_reg(25), m.rsp_reg(2) & 0xFFF
        op = w0 >> 24 & 0x7F
        name = NAMES[op] if op < 16 else hex(op)
        broken = d[0x10:0x30] != TABLE
        cnt = int.from_bytes(d[0x364:0x366], "big")
        if TABLE_OK[0] and (cnt > 0xC00 or (w1 & 0xFFFF) > 0xC00 and op in (2, 8, 10)) and not broken:
            st["lines"].append(f"  cmd {w0:08x} {w1:08x} {name:9s} count {cnt:04x} note samples at 7c0: {s16(d[0x7C0:0x7D4])}")
        if broken and TABLE_OK[0]:
            st["done"] = True
            vals = s16(d)
            st["lines"].append(f"  DISPATCH TABLE LOST. next cmd {w0:08x} {w1:08x} -> {tgt:03x}; table now {d[0x10:0x30].hex()}")
            st["lines"].append(f"  DMEM samples: min {min(vals)} max {max(vals)} zero {sum(v == 0 for v in vals)} of 2048; fc0: {d[0xFC0:0x1000].hex()} state {d[0xF90:0xFB0].hex()} left {m.rsp_reg(30)} r27 {m.rsp_reg(27):x}")

    TABLE = bytes.fromhex("1118147011dc1b381214187c125412d012ec1328140c1294" "1e24138c170c144c")
    TABLE_OK = [True]

    def gate(pc, ins):
        if pc == 0x080 and not st["done"]:
            d, _ = m.rsp_mem()
            TABLE_OK[0] = be32(d, 0xFC0) == 2
        if TABLE_OK[0]:
            rsp(pc, ins)

    m.on_rsp(gate)
    print("wait", wait, "x", x)
    for i in range(4):
        m.pad(*pattern(wait + i))
        m.frame()
        if st["done"]:
            break
    m.on_rsp(None)
    print("\n".join(st["lines"][-8:]))
