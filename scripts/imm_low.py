"""Offline. What does the RSP find when rspboot loads "microcode" from low RDRAM? Dump, disassemble and run it.

    python scripts/imm_low.py dump <x.ram> [more]            words 0x000-0x700, and which differ between the dumps
    python scripts/imm_low.py lines <x.ram> <fb png prefix>   depth values per screen line (min, max, most common), lines 0-60
"""
import collections
import pathlib
import struct
import sys

REG = "r0 r1 r2 r3 r4 r5 r6 r7 r8 r9 r10 r11 r12 r13 r14 r15 r16 r17 r18 r19 r20 r21 r22 r23 r24 r25 r26 r27 r28 r29 r30 r31".split()
C0 = ["MEM_ADDR", "DRAM_ADDR", "RD_LEN", "WR_LEN", "STATUS", "DMA_FULL", "DMA_BUSY", "SEMAPHORE", "DPC_START", "DPC_END", "DPC_CURRENT", "DPC_STATUS",
      "DPC_CLOCK", "DPC_BUFBUSY", "DPC_PIPEBUSY", "DPC_TMEM"]
IMM = {8: "addi", 9: "addiu", 10: "slti", 11: "sltiu", 12: "andi", 13: "ori", 14: "xori"}
MEM = {32: "lb", 33: "lh", 35: "lw", 36: "lbu", 37: "lhu", 39: "lwu", 40: "sb", 41: "sh", 43: "sw"}
SPEC = {0: "sll", 2: "srl", 3: "sra", 4: "sllv", 6: "srlv", 7: "srav", 32: "add", 33: "addu", 34: "sub", 35: "subu", 36: "and", 37: "or", 38: "xor", 39: "nor",
        42: "slt", 43: "sltu"}


def dis(w, pc=0):
    op, rs, rt, rd, sa, fn, im = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w >> 6 & 31, w & 63, w & 0xFFFF
    si = (im ^ 0x8000) - 0x8000
    b = f"{pc + 4 + si * 4 & 0xffc:03x}"
    if w == 0: return "nop"
    if op == 0:
        if fn == 8: return f"jr {REG[rs]}"
        if fn == 9: return f"jalr {REG[rd]},{REG[rs]}"
        if fn == 13: return "break"
        if fn in SPEC: return f"{SPEC[fn]} {REG[rd]},{REG[rs]},{REG[rt]},{sa}"
        return "reserved special"
    if op == 1: return f"{['bltz', 'bgez'][rt & 1]}{'al' if rt & 16 else ''} {REG[rs]},{b}"
    if op in (2, 3): return f"{['j', 'jal'][op - 2]} {w << 2 & 0xffc:03x}"
    if op in (4, 5, 6, 7): return f"{['beq', 'bne', 'blez', 'bgtz'][op - 4]} {REG[rs]},{REG[rt]},{b}"
    if op in IMM: return f"{IMM[op]} {REG[rt]},{REG[rs]},{si:#x}"
    if op == 15: return f"lui {REG[rt]},{im:#x}"
    if op == 16 and rs in (0, 4): return f"{'mtc0' if rs else 'mfc0'} {REG[rt]},{C0[rd & 15]}"
    if op == 16: return "cop0 other"
    if op == 18: return "vector"
    if op in (50, 58): return "vector load/store"
    if op in MEM: return f"{MEM[op]} {REG[rt]},{si:#x}({REG[rs]})"
    return "reserved"


if __name__ == "__main__":
    ims = [pathlib.Path(p).read_bytes() for p in sys.argv[2:] if p.endswith(".ram")]
    if sys.argv[1] == "dump":
        same = [len({r[a:a + 4] for r in ims}) == 1 for a in range(0, 0x700, 4)]
        print("dumps", len(ims), "words that differ below 0x700:", [hex(4 * i) for i, s in enumerate(same) if not s])
        a = 0
        while a < 0x700:
            w = struct.unpack_from(">I", ims[0], a)[0]
            if w or (a > 0 and any(ims[0][a - 4:a])):
                print(f"{a:03x} {w:08x} {dis(w)}  {''.join(chr(c) if 32 < c < 127 else '.' for c in ims[0][a:a + 4])}")
            a += 4
    else:
        for r in ims:
            for y in range(0, 60, 2):
                v = struct.unpack_from(">320H", r, 0x400 + y * 640)
                c = collections.Counter(v).most_common(3)
                print(y, "min %04x max %04x distinct %d" % (min(v), max(v), len(set(v))), [(hex(k), n) for k, n in c])
