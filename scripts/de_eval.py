"""S-13, offline model: eval_script_op (level_script.c:67-101, 0x8037E1A0) with real junk blocks written over it. Which blocks make BOTH calls after the exit of VCUtM true
(LOOP_UNTIL "register < 0" and JUMP_IF "register == -1", register 16)? Then script_L2 starts, that is levels/ending ("The End"), without stage select.
Small MIPS interpreter in Python. Float instructions count as harmless, everything unknown as a crash. Good blocks go to runs/de/eval.<len>.json and must be checked in the emulator (de_evchk.py).
    python scripts/de_eval.py <len> <blocks per slot> [pool file]"""
import struct
from de_lib import *
ln, N = int(sys.argv[1]), int(sys.argv[2]); src = sys.argv[3] if len(sys.argv) > 3 else ("pool8.json" if ln == 8 else "pool.json")
FN = 0x8037E1A0; snap = O / "eval_calls.pkl"
if not snap.exists():
    m, s, e = plain(5150); m.recompiler(False, True); L = []
    def hook(pc):
        L.append(([m.reg(i) & 0xFFFFFFFF for i in range(32)], m.vi)); L[-1] += (m.rdram(0, 0x400000), ) if len(L) == 1 else (None,)
    m.on_cpu([FN], hook)
    while len(L) < 2 and m.vi < 5200: m.frame()
    # CPU view of the stack and of the script variables, because rdram() does not see the data cache
    pickle.dump([(r, v, ram) for r, v, ram in L[:2]], open(snap, "wb"))
L = pickle.load(open(snap, "rb")); ram = bytearray(L[0][2])
L[1][0][5] = 0xFFFFFFFF     # the recorded second call is the menu's JUMP_IF 0; on the way to the ending it is JUMP_IF -1
for r, v, _ in L: print("call at VI", v, "a0", hex(r[4]), "a1", hex(r[5]), "v0", hex(r[2]), "ra", hex(r[31]), "sp", hex(r[29]))
ram[0x38BE24:0x38BE28] = struct.pack(">I", 16)                       # sRegister
base = 0x378800; ram[base:base + (0x385F90 - base)] = ROM[0xF5580:0xF5580 + 0x385F90 - base]
s32 = lambda x: (x & 0xFFFFFFFF ^ 0x80000000) - 0x80000000
class Bad(Exception): pass
def call(regs, patch, a0):
    r = list(regs); mem = {}; pc, npc, ra, sp = FN, FN + 4, regs[31], regs[29]; n = 0; hi = lo = 0
    def ph(a, k):
        if a % k or not (0x80000000 <= a < 0x80400000 or 0xA0000000 <= a < 0xA0400000): raise Bad("address")
        return a & 0x3FFFFF
    def lb(p): return mem[p] if p in mem else patch[p - a0] if a0 <= p < a0 + len(patch) else ram[p]
    def ld(a, k): p = ph(a, k); return int.from_bytes(bytes(lb(p + i) for i in range(k)), "big")
    def st(a, k, v):
        p = ph(a, k)
        if p >= 0x246000 and not 0x38BDA0 <= p < 0x38BE30 and p < 0x38F800: raise Bad("store into game memory")
        for i, b in enumerate((v & (1 << 8 * k) - 1).to_bytes(k, "big")): mem[p + i] = b
    while pc != ra:
        n += 1
        if n > 400: raise Bad("long")
        w = ld(pc, 4); op, rs, rt, rd, sh, fn = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w >> 6 & 31, w & 63; im = (w & 0xFFFF ^ 0x8000) - 0x8000; a, b = r[rs], r[rt]; t = None; nx = npc + 4; d = None
        if op == 0:
            if fn in (0, 2, 3): d = rd, b << sh if fn == 0 else b >> sh if fn == 2 else s32(b) >> sh
            elif fn in (4, 6, 7): d = rd, b << (a & 31) if fn == 4 else b >> (a & 31) if fn == 6 else s32(b) >> (a & 31)
            elif fn in (8, 9): t = a; d = (rd, npc + 4) if fn == 9 else None
            elif fn in (0x20, 0x22):
                v = s32(a) + s32(b) if fn == 0x20 else s32(a) - s32(b)
                if not -2 ** 31 <= v < 2 ** 31: raise Bad("overflow")
                d = rd, v
            elif fn in (0x21, 0x23): d = rd, a + b if fn == 0x21 else a - b
            elif fn in (0x24, 0x25, 0x26, 0x27): d = rd, (a & b, a | b, a ^ b, ~(a | b))[fn - 0x24]
            elif fn == 0x2A: d = rd, int(s32(a) < s32(b))
            elif fn == 0x2B: d = rd, int(a < b)
            elif fn in (0x18, 0x19, 0x1A, 0x1B, 0x1C, 0x1D, 0x1E, 0x1F, 0x11, 0x13, 0x0F): pass
            elif fn in (0x10, 0x12): d = rd, 0
            elif fn in (0x2C, 0x2D, 0x2E, 0x2F): d = rd, a + b if fn < 0x2E else a - b
            elif fn in (0x14, 0x16, 0x17, 0x38, 0x3A, 0x3B, 0x3C, 0x3E, 0x3F): d = rd, b << sh if fn == 0x38 else b >> sh if fn in (0x3A, 0x3B) else 0
            else: raise Bad("reserved")
        elif op == 1:
            if rt & 15 > 3: raise Bad("reserved")
            c = s32(a) < 0 if not rt & 1 else s32(a) >= 0
            if rt & 16: d = 31, npc + 4
            if c: t = npc + 4 * im
            elif rt & 2: pc, npc = npc + 4, npc + 8; r[31] = d[1] if d else r[31]; continue
        elif op in (2, 3):
            t = npc & 0xF0000000 | (w & 0x3FFFFFF) << 2; d = (31, npc + 4) if op == 3 else None
        elif op in (4, 5, 6, 7, 20, 21, 22, 23):
            k = op & 3; c = a == b if k == 0 else a != b if k == 1 else s32(a) <= 0 if k == 2 else s32(a) > 0
            if c: t = npc + 4 * im
            elif op > 7: pc, npc = npc + 4, npc + 8; continue
        elif op == 8:
            v = s32(a) + im
            if not -2 ** 31 <= v < 2 ** 31: raise Bad("overflow")
            d = rt, v
        elif op in (9, 24, 25): d = rt, a + im
        elif op == 10: d = rt, int(s32(a) < im)
        elif op == 11: d = rt, int(a < im & 0xFFFFFFFF)
        elif op in (12, 13, 14): d = rt, (a & im & 0xFFFF, a | w & 0xFFFF, a ^ w & 0xFFFF)[op - 12]
        elif op == 15: d = rt, w << 16
        elif op == 17: pass                                             # float: harmless here
        elif op in (32, 33, 35, 36, 37, 39, 55, 48, 52): k = {32: 1, 33: 2, 35: 4, 36: 1, 37: 2, 39: 4, 55: 8, 48: 4, 52: 8}[op]; v = ld(a + im & 0xFFFFFFFF, k); d = rt, (v ^ 1 << 8 * k - 1) - (1 << 8 * k - 1) if op in (32, 33, 35, 48) else v
        elif op in (40, 41, 43, 63): k = {40: 1, 41: 2, 43: 4, 63: 8}[op]; st(a + im & 0xFFFFFFFF, k, b)
        elif op in (34, 38, 42, 46, 26, 27, 44, 45): ph(a + im & 0xFFFFFFFC, 4); raise Bad("unaligned access, not modelled")
        elif op in (49, 53): ld(a + im & 0xFFFFFFFF, 4 if op == 49 else 8)
        elif op in (57, 61): st(a + im & 0xFFFFFFFF, 4 if op == 57 else 8, 0)
        elif op == 47: pass
        else: raise Bad("reserved")
        if d and d[0]: r[d[0]] = d[1] & 0xFFFFFFFF
        pc, npc = npc, (t & 0xFFFFFFFF if t is not None else nx)
    if r[29] != sp: raise Bad("stack")
    return r[2]
print("unchanged:", [call(r, b"", 0) for r, _, _ in L])
pool = [bytes.fromhex(x)[:ln] for x in json.load(open(ROOT / "runs/bs" / src))]; rng = random.Random(77); good = []; T0 = time.time(); tot = collections.Counter()
for a in range(FN - ln + 8 & 0x7FFFF8, 0x37E2C4, 8):
    c = collections.Counter()
    for d in rng.sample(pool, min(N, len(pool))):
        try: k = tuple(bool(call(r, d, a)) for r, _, _ in L)
        except Bad as x: k = str(x)
        c[k] += 1
        if k == (True, True): good.append((a, d.hex()))
    tot.update(c); print(hex(a), "both true", c[True, True], "only until", c[True, False], "only if", c[False, True], "as before", c[False, False], "of", sum(c.values()), flush=True)
json.dump(good, open(O / f"eval.{ln}.json", "w")); print("RESULT len", ln, "good", len(good), dict((str(k), v) for k, v in tot.most_common()), "seconds", round(time.time() - T0))
