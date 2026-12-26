"""RESEARCH ONLY (L2: RDRAM written through KSEG1, like RSP DMA). 256 rows with real pictures as image, random addresses, plain build, VCUtM or moat.
Counts every way to an ending (code, level script, warp variables). Unlike big_surv.py nothing else is damaged by the derail itself.

    python scripts/big_real.py <n> <seed> <out.jsonl> [moat]
A hung emulator call is killed after 25 s, counted as dead, and the search goes on in a new process with seed + 1000.
"""
import ctypes
import glob
import json
import os
import random
import struct
import subprocess
import sys
import threading
import time

from big_script import CUR, S, T, m
from n64 import sym
from rsp_lib import RUNS

n, seed, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
r, w32, u32 = random.Random(seed), m.d.n64_w32, ctypes.c_uint32
SEQ = sym("sCreditsSequence")
pics = []
for p in glob.glob(str(RUNS / "*_rdram.bin")) + glob.glob(str(RUNS / "imm_caps/*_0.ram")):
    b = open(p, "rb").read()[0x3CE430:0x3D2FE0]
    if b not in pics: pics.append(b)
tick, done = [time.time()], [0]


def dog():
    while True:
        time.sleep(2)
        if time.time() - tick[0] > 25:
            with open(out, "a") as f: print(json.dumps(dict(res="dead", hung=True)), file=f)
            left = n - done[0] - 1
            if left > 0:
                subprocess.Popen([sys.executable, __file__, str(left), str(seed + 1000), out] + sys.argv[4:], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            os._exit(1)


threading.Thread(target=dog, daemon=True).start()
for i in range(n):
    A = r.randrange(0xE02000, 0x1400000) & 0xFFFFF8
    b = r.choice(pics)
    o, sh = r.randrange(0, len(b) - 0x1000, 8), r.randrange(0, 0x1000, 8)
    img = b[o:o + 0x1000]
    img = struct.unpack(">1024I", img[sh:] + img[:sh])      # DMEM wraps, so the row may start anywhere
    img = [u32(v) for v in img]
    m.load(S)
    for q in range(256):
        a = A + 0x1FF8 * q & 0xFFFFFF
        for k in range(0, max(0, min(0x1000, 0x400000 - a)), 4):
            w32(u32(0xA0000000 | a + k), img[k >> 2])
    frozen, last = 0, None
    for v in range(150):
        m.frame(); t = m.u32(T); frozen, last = (frozen + 1 if t == last else 0), t
        if frozen > 25: break
    c, cr, run = m.u32(CUR), m.u32(sym("gCurrCreditsEntry")), frozen < 25
    at = m.read(c & ~3, 8).hex() if 0x80000000 <= c < 0x80400000 else "-"
    end = at == "0304000105080000" or m.s16(sym("gCurrLevelNum")) == 25 or SEQ <= cr < SEQ + 0x200 or m.u16(sym("sDelayedWarpOp")) in (0x15, 0x17)
    g = sym("gGameLoopThread")
    with open(out, "a") as f:
        print(json.dumps(dict(A=A, res="END" if run and end else "alive" if run else "dead", mark=end, pc=hex(m.u32(g + 0x11C)), cause=hex(m.u32(g + 0x120)),
                              fault=hex(m.u32(sym("__osFaultedThread"))), cur=hex(c), lvl=m.s16(sym("gCurrLevelNum")))), file=f)
    tick[0], done[0] = time.time(), i + 1
