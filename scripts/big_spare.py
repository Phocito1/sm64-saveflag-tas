"""Pure arithmetic. Which 24-bit write addresses (256 rows of 0x1000, step 0x1ff8) spare a list of memory blocks and still touch CPU code?
Blocks: everything The End needs, taken from big_vital.py (natural states) and the source."""
import collections
A = range(0, 0x1000000, 8)
def covmask(lo, hi):
    """set of A (index A>>3) whose rows overlap [lo, hi)"""
    m = bytearray(1 << 21)
    for q in range(256):
        a0 = lo - 0xFFF - 0x1FF8 * q; a1 = hi - 0x1FF8 * q    # a0 <= A < a1
        for a in range((a0 + 7) & ~7, a1, 8): m[(a & 0xFFFFFF) >> 3] = 1
    return m
def run(name, blocks):
    ms = [(n, covmask(lo, hi)) for n, lo, hi in blocks]
    touch = [0] * (1 << 21)
    code = covmask(0x246000, 0x334000)
    alive = sum(1 for i in range(1 << 21) if code[i])
    print(name, "addresses that touch code", alive, "of", 1 << 21)
    left = bytearray(code)
    for n, m in ms:
        left = bytearray(a & (1 - b) for a, b in zip(left, m)); print("   after sparing", n, sum(left))
    ok = [i << 3 for i in range(1 << 21) if left[i]]
    print("   left", len(ok), [hex(a) for a in ok[:4]], [hex(a) for a in ok[-4:]])
    return ok
ENGINE = [("script engine 380690-380684 and its variables", 0x8037E2C4 & 0xFFFFFF, 0x380684), ("engine data and variables", 0x38B8B8, 0x38BE40), ("threads, Mario, warp variables", 0x33A730, 0x33B260), ("game stack top", 0x206A00, 0x206E00)]
V = [("main script", 0x7E3C8, 0x7E460), ("level table return", 0x7E71C, 0x7E720), ("pool states 7e1c0", 0x7E1C0, 0x7E1F0), ("pool states fa1d0", 0xFA1D0, 0xFA1E0), ("top pool state", 0xFACD0, 0xFACE0), ("current command", 0xFA3CC, 0xFA3E0)]
M = [("main script", 0x7E3C8, 0x7E460), ("level table return", 0x7E6F4, 0x7E6F8), ("pool states 7e1c0", 0x7E1C0, 0x7E1F0), ("pool states fa1d0", 0xFA1D0, 0xFA1E0), ("top pool state", 0xFB240, 0xFB250), ("current command", 0xFA838, 0xFA84C)]
if __name__ == "__main__":
    run("VCUtM", V + ENGINE); run("moat", M + ENGINE)
