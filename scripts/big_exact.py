"""RESEARCH ONLY (L2: RDRAM written through KSEG1, like RSP DMA). Two exhaustive checks with 256 rows, plain build, VCUtM (or moat).

    python scripts/big_exact.py warp <log> 0 [moat]      one row starts exactly at 0x33B250, or ends right behind it, for every 12th row number and 3 best-case images
    python scripts/big_exact.py pages <log> 0 [moat]     the 64 write addresses a picture handler gives by itself (0x?1a8..0x?1c8, 0x?270, 0x?278, 0x?330), real pictures
"""
import collections, ctypes, glob, random, struct, sys, threading, time, os
from big_script import CUR, S, T, ending, m
from n64 import sym
from rsp_lib import RUNS
w32, u32, SEQ = m.d.n64_w32, ctypes.c_uint32, sym("sCreditsSequence")
LOG, SKIP, count = sys.argv[2], int(sys.argv[3]), [-1]     # log file, trials already done
tick = [time.time(), None]
def dog():
    while True:
        time.sleep(3)
        if time.time() - tick[0] > (60 if "interp" in sys.argv else 15):
            import subprocess
            with open(LOG, "a") as f: print("hang (dead)", tick[1], file=f)
            subprocess.Popen([sys.executable, __file__] + sys.argv[1:3] + [str(count[0] + 1)] + sys.argv[4:], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            os._exit(1)
threading.Thread(target=dog, daemon=True).start()
def go(A, img, vis=150):
    count[0] += 1
    if count[0] < SKIP: return None
    m.load(S)
    img = [u32(v) for v in struct.unpack(">1024I", img)]
    for q in range(256):
        a = A + 0x1FF8 * q & 0xFFFFFF
        for k in range(0, max(0, min(0x1000, 0x400000 - a)), 4): w32(u32(0xA0000000 | a + k), img[k >> 2])
    frozen, last, end = 0, None, False
    for v in range(vis):
        m.frame(); t = m.u32(T); frozen, last = (frozen + 1 if t == last else 0), t
        cr = m.u32(sym("gCurrCreditsEntry")); c = m.u32(CUR)
        if SEQ <= cr < SEQ + 0x200 or ending(): end = True
        if frozen > 25: break
    tick[0] = time.time()
    return "END and running" if end and frozen < 25 else "END seen, then dead" if end else "alive" if frozen < 25 else "dead"
C = collections.Counter()
if "interp" in sys.argv: m.recompiler(cpu=False, rsp=False)      # the recompiler gets stuck on rows of zeros
P = bytes.fromhex("0000001700010000")
if sys.argv[1] == "warp":
    for name, img, at in (("zeros, payload first", P + bytes(0xFF8), 0x33B250), ("payload repeated", P * 512, 0x33B250), ("zeros, payload last", bytes(0xFF8) + P, 0x33B258 - 0x1000)):
        for k in range(int(sys.argv[4]), 256, 12):      # every 12th row number; many of these runs hang the emulator, 15 s each
            tick[1] = (name, k); r = go(at - 0x1FF8 * k, img)
            if r:
                g = sym("gGameLoopThread")
                with open(LOG, "a") as f: print(name, "|", k, "|", hex(at - 0x1FF8 * k & 0xFFFFFF), "| cpu", hex(m.reg(32) & 0xFFFFFFFF), "game", hex(m.u32(g + 0x11C)), "op", m.read(0x8033B250, 8).hex(), "|", r, file=f)
    open(LOG, "a").write("DONE\n")
else:
    pics = []
    for p in glob.glob(str(RUNS / "*_rdram.bin")) + glob.glob(str(RUNS / "imm_caps/*_0.ram")):
        b = open(p, "rb").read()[0x3CE430:0x3D2FE0]
        if b not in pics: pics.append(b)
    r = random.Random(5)
    for base in (0x1A8, 0x1B0, 0x1B8, 0x1C0, 0x1C8, 0x270, 0x278, 0x330):
        for pg in range(8):
            for _ in range(5):
                b = r.choice(pics); o = r.randrange(0, len(b) - 0x1000, 8)
                tick[1] = (base, pg); q = go(pg << 12 | base, b[o:o + 0x1000])
                if q:
                    with open(LOG, "a") as f: print("page", "|", hex(base), "|", pg, "|", q, file=f)
    open(LOG, "a").write("DONE\n")




