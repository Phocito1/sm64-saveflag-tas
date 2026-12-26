"""Scalar RSP interpreter for what happens right after the "silent" derail reads a framebuffer row into DMEM.

Input: RDRAM, the address where the audio command list ends, the IMEM image and the scalar registers taken from a traced
derail (runs/rsp_silent_regs.json, made by rsp_snap.py). Stops at the first vector instruction, because those need the
real core. Every interesting result has to be checked with the full core (rsp_picture.py --verify).
"""
import struct

M = 0xFFFFFFFF


def s32(v): return (v & M ^ 0x80000000) - 0x80000000
def s16(v): return (v & 0xFFFF ^ 0x8000) - 0x8000


class Sim:
    def __init__(self, rdram, imem, regs, limit=3000):
        self.ram, self.im, self.r = rdram, bytearray(imem), [v & M for v in regs]
        self.d = bytearray(4096)
        self.dma, self.limit = [], limit
        self.sp = self.dr = 0
        self.writes = []

    def rd(self, a, n):
        a &= 0xFFFFFF
        b = self.ram[a:a + n]
        return b + bytes(n - len(b))

    def dma_read(self, sp, dram, ln):
        """Only the last write to every byte matters, so go through the rows backwards until the bank is full."""
        length, count, skip = (ln & 0xFF8) + 8, ln >> 12 & 0xFF, ln >> 20 & 0xFF8
        bank = self.im if sp & 0x1000 else self.d
        base, dram = sp & 0xFF8, dram & 0xFFFFF8
        filled, need = bytearray(512), 512
        for row in range(count, -1, -1):
            src = dram + row * (length + skip)
            data = self.rd(src, length)
            o = base + row * length
            for i in range(length - 8, -8, -8):
                a = o + i & 0xFF8
                if not filled[a >> 3]:
                    bank[a:a + 8] = data[i:i + 8]
                    filled[a >> 3] = 1
                    need -= 1
            if not need:
                break
        self.dma.append(("R", dram, sp & 0x1FF8, length, count, skip))

    def dma_write(self, sp, dram, ln):
        length, count, skip = (ln & 0xFF8) + 8, ln >> 12 & 0xFF, ln >> 20 & 0xFF8
        self.dma.append(("W", dram & 0xFFFFF8, sp & 0x1FF8, length, count, skip))
        bank = self.im if sp & 0x1000 else self.d
        self.writes.append((dram & 0xFFFFF8, length, count, skip, bytes(bank[(sp + i) & 0xFFF] for i in range(32))))

    def lw(self, a): return int.from_bytes(bytes(self.d[(a + i) & 0xFFF] for i in range(4)), "big")
    def lh(self, a): return self.d[a & 0xFFF] << 8 | self.d[(a + 1) & 0xFFF]

    def sw(self, a, v, n):
        for i in range(n):
            self.d[(a + i) & 0xFFF] = v >> 8 * (n - 1 - i) & 0xFF

    def run(self, pc, count_instr=0):
        """Returns why it stopped: BREAK, VEC pc, LIMIT."""
        r, npc = self.r, None
        pc &= 0xFFC
        for n in range(self.limit):
            i = int.from_bytes(self.im[pc:pc + 4], "big")
            op, rs, rt, rd, sh, fn, imm = i >> 26, i >> 21 & 31, i >> 16 & 31, i >> 11 & 31, i >> 6 & 31, i & 63, i & 0xFFFF
            simm = s16(imm)
            here, delay = pc, npc is not None
            pc, npc = (npc if delay else (pc + 4 & 0xFFC)), None
            tgt = None
            if op == 0:
                if fn == 0: v = r[rt] << sh
                elif fn == 2: v = r[rt] >> sh
                elif fn == 3: v = s32(r[rt]) >> sh
                elif fn == 4: v = r[rt] << (r[rs] & 31)
                elif fn == 6: v = r[rt] >> (r[rs] & 31)
                elif fn == 7: v = s32(r[rt]) >> (r[rs] & 31)
                elif fn in (8, 9):
                    tgt, v = r[rs] & 0xFFC, None
                    if fn == 9: v = here + 8 & 0xFFC
                    else: rd = 0
                elif fn == 13: return "BREAK", here, n
                elif fn in (32, 33): v = r[rs] + r[rt]
                elif fn in (34, 35): v = r[rs] - r[rt]
                elif fn == 36: v = r[rs] & r[rt]
                elif fn == 37: v = r[rs] | r[rt]
                elif fn == 38: v = r[rs] ^ r[rt]
                elif fn == 39: v = ~(r[rs] | r[rt])
                elif fn == 42: v = int(s32(r[rs]) < s32(r[rt]))
                elif fn == 43: v = int(r[rs] < r[rt])
                else: v, rd = 0, 0
                if v is not None and rd: r[rd] = v & M
            elif op == 1:
                take = (s32(r[rs]) < 0) != bool(rt & 1)
                if rt & 0x10: r[31] = here + 8 & 0xFFC
                if take: tgt = here + 4 + simm * 4 & 0xFFC
            elif op in (2, 3):
                tgt = i * 4 & 0xFFC
                if op == 3: r[31] = here + 8 & 0xFFC
            elif op in (4, 5, 6, 7):
                take = {4: r[rs] == r[rt], 5: r[rs] != r[rt], 6: s32(r[rs]) <= 0, 7: s32(r[rs]) > 0}[op]
                if take: tgt = here + 4 + simm * 4 & 0xFFC
            elif op in (8, 9, 10, 11, 12, 13, 14, 15):
                v = [lambda: r[rs] + simm, lambda: r[rs] + simm, lambda: int(s32(r[rs]) < simm), lambda: int(r[rs] < simm & M),
                     lambda: r[rs] & imm, lambda: r[rs] | imm, lambda: r[rs] ^ imm, lambda: imm << 16][op - 8]()
                if rt: r[rt] = v & M
            elif op == 16:
                if rs == 0:  # mfc0: DMAs finish at once, queue never full, semaphore free, DPC status idle
                    v = {0: self.sp, 1: self.dr, 4: 0, 5: 0, 6: 0, 7: 0}.get(rd, 0)
                    if rt: r[rt] = v
                elif rs == 4:
                    v = r[rt]
                    if rd == 0: self.sp = v & 0x1FF8
                    elif rd == 1: self.dr = v & 0xFFFFF8
                    elif rd == 2: self.dma_read(self.sp, self.dr, v)
                    elif rd == 3: self.dma_write(self.sp, self.dr, v)
                    elif rd == 4 and v & 2: return "HALT", here, n
                    elif rd in (8, 9): self.dma.append(("RDP", v & 0xFFFFFF, rd, 0, 0, 0))
            elif op == 18 or op in (0x32, 0x3A):
                return "VEC", here, n
            elif op in (0x20, 0x24):
                v = self.d[r[rs] + simm & 0xFFF]
                if rt: r[rt] = (v ^ 0x80) - 0x80 & M if op == 0x20 else v
            elif op in (0x21, 0x25):
                v = self.lh(r[rs] + simm)
                if rt: r[rt] = s16(v) & M if op == 0x21 else v
            elif op in (0x23, 0x27):
                if rt: r[rt] = self.lw(r[rs] + simm)
                elif 0: pass
            elif op == 0x28: self.sw(r[rs] + simm, r[rt], 1)
            elif op == 0x29: self.sw(r[rs] + simm, r[rt], 2)
            elif op == 0x2B: self.sw(r[rs] + simm, r[rt], 4)
            if tgt is not None and not delay:
                npc = tgt
            r[0] = 0
        return "LIMIT", pc, self.limit


def silent(rdram, end, snap, limit=3000):
    """Continue from the moment the first long read of a silent derail has been queued with the list ending at `end`."""
    s = Sim(rdram, snap["imem"], snap["regs"], limit)
    s.d[:] = bytes(4096)
    s.d[0xF90:0x1000] = snap["tail"]
    s.r[28], s.r[27] = end, 0
    return s, s.run(0x0B8)


def load_snap(path):
    import json
    j = json.load(open(path))
    return dict(imem=bytes.fromhex(j["imem"]), regs=j["regs"], tail=bytes.fromhex(j["tail"]))
