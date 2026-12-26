"""S-10: disassemble US code from the built image. python scripts/bs_dis.py <symbol or hex> [bytes]"""
import sys, bisect, capstone as cs
from n64 import symbols, sym, ROOT
rom = (ROOT / "roms/baserom.us.z64").read_bytes()
S = sorted((a, n) for n, a in symbols().items() if a >= 0x80246000)
def name(a):
    i = bisect.bisect_right(S, (a, "~")) - 1
    return f"{S[i][1]}+{a - S[i][0]:x}" if i >= 0 else hex(a)
def rom_of(a):
    if 0x80246000 <= a < 0x80338000: return a - 0x80246000 + 0x1000
    if 0x80378800 <= a < 0x80390000: return a - 0x80378800 + 0xF5580
if __name__ == "__main__":
    a = int(sys.argv[1], 16) if sys.argv[1].startswith("0x") else sym(sys.argv[1])
    n = int(sys.argv[2], 0) if len(sys.argv) > 2 else next(x for x, _ in S if x > a) - a
    md = cs.Cs(cs.CS_ARCH_MIPS, cs.CS_MODE_MIPS64 | cs.CS_MODE_BIG_ENDIAN); md.skipdata = True
    o = rom_of(a)
    for i in md.disasm(rom[o:o + n], a):
        t = ""
        if i.mnemonic == "jal": t = name(int(i.op_str, 16))
        print(f"{i.address:08x} {i.bytes.hex()} {i.mnemonic} {i.op_str} {t}")
