"""S-18: small RSP disassembler for the audio microcode in IMEM of a recorded state.  python scripts/sv_dis.py <from hex> <to hex>"""
import sys, struct
from sv_lib import *
def dis(w, pc):
    op, rs, rt, rd, sa, im = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w >> 6 & 31, w & 0xFFFF; s = im - (im >> 15 << 16); bt = (pc + 4 + 4 * s) & 0xFFC
    R = {0: "sll", 2: "srl", 3: "sra", 4: "sllv", 6: "srlv", 7: "srav", 8: "jr", 9: "jalr", 13: "break", 32: "add", 33: "addu", 34: "sub", 35: "subu", 36: "and", 37: "or", 38: "xor", 39: "nor", 42: "slt", 43: "sltu"}
    I = {8: "addi", 9: "addiu", 10: "slti", 11: "sltiu", 12: "andi", 13: "ori", 14: "xori", 15: "lui"}; M = {32: "lb", 33: "lh", 35: "lw", 36: "lbu", 37: "lhu", 40: "sb", 41: "sh", 43: "sw"}
    if w == 0: return "nop"
    if op == 0:
        f = w & 63
        return f"{R.get(f, '?')} r{rs}" if f in (8,) else f"{R.get(f, '?')} r{rd},r{rt},{sa}" if f < 4 else "break" if f == 13 else f"{R.get(f, '?')} r{rd},r{rs},r{rt}"
    if op == 1: return f"{'bgez' if rt & 1 else 'bltz'} r{rs},{bt:03x}"
    if op in (2, 3): return f"{'j' if op == 2 else 'jal'} {w << 2 & 0xffc:03x}"
    if op in (4, 5): return f"{'beq' if op == 4 else 'bne'} r{rs},r{rt},{bt:03x}"
    if op in (6, 7): return f"{'blez' if op == 6 else 'bgtz'} r{rs},{bt:03x}"
    if op in I: return f"{I[op]} r{rt},r{rs},{s:#x}"
    if op in M: return f"{M[op]} r{rt},{s:#x}(r{rs})"
    if op == 16: return f"{'mfc0' if rs == 0 else 'mtc0'} r{rt},c{rd & 15}"
    if op in (50, 58):
        o = (w & 127) - (w >> 6 & 1) * 128; n = ["b", "s", "l", "d", "q", "r", "p", "u"][rd] if rd < 8 else str(rd); return f"{'l' if op == 50 else 's'}{n}v v{rt}[{w >> 7 & 15}],{o * [1, 2, 4, 8, 16, 16, 8, 8][rd if rd < 8 else 0]:#x}(r{rs})"
    if op == 18:
        e = w >> 21 & 15
        if not w >> 25 & 1: return f"{ {0: 'mfc2', 4: 'mtc2'}.get(rs, '?') } r{rt},v{rd}[{w >> 7 & 15}]"
        V = {0: "vmulf", 4: "vmudl", 5: "vmudm", 6: "vmudn", 7: "vmudh", 8: "vmacf", 12: "vmadl", 13: "vmadm", 14: "vmadn", 15: "vmadh", 16: "vadd", 17: "vsub", 0x15: "vsubc", 0x1d: "vsar", 0x23: "vge", 0x24: "vcl", 0x28: "vand", 0x2c: "vxor"}
        return f"{V.get(w & 63, hex(w & 63))} v{sa},v{rd},v{rt}[e{e}]"
    return f"?? {w:08x}"
if __name__ == "__main__":
    E = evaluator(); S, X, J = cmsounds(); i = state(E, S.most_common(1)[0][0]); d, im = C.create_string_buffer(4096), C.create_string_buffer(4096); E.d.sv_dmem(i, d, im); a, b = int(sys.argv[1], 16), int(sys.argv[2], 16)
    print("stop pc %03x" % E.d.sv_stop(i)); print("dispatch", [f"{v & 0xffff:03x}" for v in struct.unpack(">16H", d.raw[0x10:0x30])])
    for pc in range(a, b, 4): w = struct.unpack(">I", im.raw[pc:pc + 4])[0]; print(f"{pc:03x} {w:08x} {dis(w, pc)}")
