"""Review of N-05. RESEARCH ONLY (L2, forced RDRAM writes). The "clean" offline hit (task 9418 of trigger line 18, sample 0x65210, position 3527.19,
rate 3.9115) forced in ares with real pictures. The input is replayed from power-on; right before task 9418 the note's volume mix
(two commands) is replaced by a load of the DMEM bytes 0x5c0-0xf87 that the offline model had at that point, with the hit's samples in TEMP.

    python verify/pool_force18.py offline                   does the edited list still give the hit in the offline model?
    python verify/pool_force18.py force|same|control <VIs>  force = hit samples, same = the natural samples through the same edit, control = no write
"""
import ctypes, json, pathlib, pickle, struct, sys, zlib
ROOT = pathlib.Path("C:/data/N64")
sys.path[:0] = [str(ROOT / "scripts/pool"), str(ROOT / "scripts"), str(ROOT / "search")]
G, SCR, LO, HI = 95, 0x3FE000, 0x5C0, 0xF88
W = [0x08000000, HI - LO, 0x04000000, SCR]       # SETBUFF in = TEMP, count; LOADBUFF
mode = sys.argv[1]
hitd, natd = (ROOT / "runs/pool_review/hit_dmem.bin").read_bytes(), (ROOT / "runs/pool_review/natural_dmem.bin").read_bytes()


def show(log, n=14):
    return " ".join(f"{'W' if x[0] else 'R'}{x[1]:06x}<{x[2]:03x} l{x[3] + 8:x} c{x[4] + 1}" for x in log[:n])


if mode == "offline":
    from check import Sim
    c = pickle.load(open(ROOT / "runs/pool/cap2/rsp_vc_all_18.pkl", "rb"))["tasks"][2]
    ram0 = zlib.decompress(c["ram"]); a = c["list"][0]
    for nm, d in (("natural list, not edited", None), ("edited, natural samples", natd), ("edited, hit samples", hitd)):
        r = bytearray(ram0)
        if d:
            struct.pack_into(">4I", r, a + 8 * G, *W); r[SCR:SCR + HI - LO] = d[LO:HI]
        s = Sim(); s.load(bytes(r), c["dmem"], c["imem"]); s.run(0, 3000000)
        k = next(i for i, x in enumerate(s.log) if x[2] == 0x7C0 and x[3] == 0x30 and x[4] == 8) if any(x[2] == 0x7C0 and x[4] == 8 for x in s.log) else 0
        print(nm, s.why, "DMAs", len(s.log), "from the pan load on:", show(s.log[max(0, k - 1):]))
    sys.exit()

import rsp_vk  # noqa: F401
from n64 import N64, sym
from rsp_poweron import entries
e, watch = entries(str(ROOT / "runs/rsp_vc_all.jsonl"), 18)
m = N64(); m.movie(e + [0x00100000] * 6000)
while m.vi < 5009: m.frame()
m.dma_log(True); done = []


def hook(pc):
    d, _ = m.rsp_mem()
    if struct.unpack_from(">I", d, 0xFC0)[0] != 2 or done: return
    a, n = struct.unpack_from(">II", d, 0xFF0)
    if n < 8 * 100 or struct.unpack(">II", m.rdram(a + 8 * 97, 8)) != (0x08000200, 0x000080ED): return
    done.append((m.vi, m.rsp_tasks + 1, hex(a), n // 8))
    if mode != "control":
        d = hitd if mode == "force" else natd
        for i, v in enumerate(W): m.w32(0xA0000000 + a + 8 * G + 4 * i, v)
        for i in range(0, HI - LO, 4): m.w32(0xA0000000 + SCR + i, struct.unpack_from(">I", d, LO + i)[0])


m.recompiler(cpu=False, rsp=True); m.on_cpu([sym("osSpTaskStartGo")], hook)
before = m.read(0x80207700, 0x70)
for _ in range(16):
    m.frame()
    lg = m.dma_log(True)
    for t in sorted({x[7] for x in lg if x[4]}):
        q = [x for x in lg if x[7] == t and x[6] < 0x1000]; k = next(i for i, x in enumerate(q) if x[4])
        print("vi", m.vi, "task", t, "DMAs", len(q), show(q[max(0, k - 1):], 12), flush=True)
print(mode, "edited task", done, "save block changed", m.read(0x80207700, 0x70) != before)
print("  before", before[:0x38].hex()); print("  after ", m.read(0x80207700, 0x38).hex(), "RDRAM", m.rdram(0x207700, 0x38).hex())
m.recompiler(cpu=True, rsp=True); m.on_cpu([], None); T, P = sym("gGlobalTimer"), sym("gMarioStates"); last, z = None, 0
for k in range(int(sys.argv[2]) // 10):
    t = m.u32(T); m.frame(10); z = z + 1 if m.u32(T) == t else 0
    s = (m.s16(sym("gCurrLevelNum")), hex(m.u32(P + 0xC)), m.s16(sym("gCurrSaveFileNum")), m.s16(P + 0xAA))
    if s != last: print("vi", m.vi, "timer", m.u32(T), "level", s[0], "action", s[1], "file", s[2], "stars", s[3], flush=True); last = s
    if z > 6: print("GAME STOPPED"); break
print("end vi", m.vi, "timer", m.u32(T), "save now", m.read(0x80207700, 0x38).hex())
