"""S-13, offline model: junk over the main level script in RAM (segment 0x15, levels/scripts.c, loaded once at file start). Walks the script commands after the exit of VCUtM (it comes back at +0x1E0, register 16)
and counts the blocks that reach +0x238 (script_L2 = "The End") or +0x1E8: there four zero bytes read as EXECUTE with entry pointer 0x15000238, which is script_L2 too.
    python scripts/de_scr.py <len> <blocks, 0 = all> [pool file]   -> runs/de/scr.<len>.json (good blocks, to be checked with de_evchk.py)"""
from de_lib import *
S = ROM[0x2ABCA0:0x2AC6B0]
NEXT = {0x0F, 0x10, 0x14, 0x20, 0x24, 0x26, 0x27, 0x28, 0x2A, 0x2C, 0x2E, 0x2F, 0x30, 0x31, 0x32, 0x33, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x3C, 0x13, 0x03, 0x04, 0x08, 0x0A}
def walk(p, a):
    """p patch, a its offset. -> ending | table (normal level choice) | splash | loop | dead"""
    g = lambda o: p[o - a] if a <= o < a + len(p) else S[o] if 0 <= o < len(S) else 0xFF
    w = lambda o: int.from_bytes(bytes(g(o + i) for i in range(4)), "big")
    o, st, sleeps = 0x1E0, [0x1C8], 0
    for n in range(60):
        if o == 0x1E8 and w(o) == 0 and w(o + 12) == 0x15000238 or o == 0x238 and w(o) == 0x0110000E and w(o + 4) == 0x4AC4B0 and w(o + 8) == 0x4AC570 and w(o + 12) == 0x0E000000: return "ending", sleeps
        if o == 0x228: return "splash", sleeps
        if o == 0x1D8 and w(o) == 0x06080000 and w(o + 4) == 0x15000278: return "table", sleeps
        if o == 0x1C8 and w(o) == 0x00100014 and w(o + 12) == 0x14000118 and w(o + 4) == 0x2A6120 and w(o + 8) == 0x2A65B0: o += 16; continue
        t, s = g(o), g(o + 1)
        if t == 0x0B:
            if o % 4: return "dead", 0
            op, v = g(o + 2), w(o + 4); v = (v ^ 1 << 31) - (1 << 31); r = 16
            if [r & v, not r & v, r == v, r != v, r < v, r <= v, r > v, r >= v][op] if op < 8 else False: o += s; continue
            o = st[0]; continue
        if t == 0x0C:
            if o % 4: return "dead", 0
            op, v = g(o + 2), w(o + 4); v = (v ^ 1 << 31) - (1 << 31); r = 16
            if [r & v, not r & v, r == v, r != v, r < v, r <= v, r > v, r >= v][op] if op < 8 else False:
                x = w(o + 8)
                if x >> 24 != 0x15: return "dead", 0
                o = x & 0xFFFFFF; continue
            if not s: return "dead", 0
            o += s; continue
        if t not in NEXT or not s: return "dead", 0
        if t in (3, 4):
            if o & 1: return "dead", 0
            sleeps += g(o + 2) << 8 | g(o + 3)
            if g(o + 2) & 0xFC: return "dead", 0                       # more than 1023 frames
        if t in (0x13, 0x24, 0x31, 0x33, 0x36, 0x37, 0x38) and o & 1 and t in (0x13, 0x37, 0x38): return "dead", 0
        if t == 0x0F:
            o += s
            while g(o) == 0x10 and g(o + 1): o += g(o + 1)
            s = g(o + 1)
        o += s
    return "loop", sleeps
if __name__ == "__main__":
    ln, N = int(sys.argv[1]), int(sys.argv[2]); src = sys.argv[3] if len(sys.argv) > 3 else ("pool8.json" if ln == 8 else "pool.json")
    print("unchanged", walk(b"", 0)); pool = [bytes.fromhex(x)[:ln] for x in json.load(open(ROOT / "runs/bs" / src))]
    if N and N < len(pool): pool = random.Random(78).sample(pool, N)
    good, tot = [], 0
    for a in range(0x1D0 - ln & ~7, 0x240, 8):
        c = collections.Counter(walk(d, a)[0] for d in pool)
        if c["ending"]: good += [(0x7E200 + a, d.hex()) for d in pool if walk(d, a)[0] == "ending"][:400]
        tot += c["ending"]; print(hex(a), hex(0x7E200 + a), dict(c), flush=True)
    json.dump(good, open(O / f"scr.{ln}.json", "w")); print("RESULT len", ln, "blocks", len(pool), "endings summed over all places", tot, "=", tot / len(pool), "of one sure place")
