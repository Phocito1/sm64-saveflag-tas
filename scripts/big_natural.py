"""INPUT ONLY, from power-on, real pictures, no memory writes, no state loads: the natural 256-row write of runs/rsp_vc_in_2232.jsonl line 1.
    python scripts/big_natural.py [stereo]        stereo = same inputs behind the public movie's own menu (control)
Prints what the write covered, the image it left, and what the CPU, its threads, stacks and vectors look like afterwards."""
import collections
import json
import sys

import rsp_vk  # noqa: F401
import m64lib
from big_lib import RUNS, SHIFT, THREADS, near
from n64 import N64, sym
from rsp_lib import symbolize

stereo = len(sys.argv) > 1
h = json.loads(open(RUNS / "rsp_vc_in_2232.jsonl").read().splitlines()[1])
first = h.get("first", 2190)
tail = [int(v, 16) for v in h["tail"]]
off = 0 if stereo else SHIFT
e = (m64lib.load()[:first] if stereo else m64lib.headset()[:first + SHIFT]) + tail
m = N64()
m.movie(e + [0x00100000] * 3000)
while m.polls < first + off + len(tail) - 40:
    m.frame()
m.dma_log(True)
lowx = (0.0, 0, 0.0)
T, last, frozen, big, pre, n = sym("gGlobalTimer"), -1, 0, [], None, 0
while n < 140 and frozen < 40:
    old = m.rdram()
    o = m.u32(sym('gMarioObject'))
    lowx = min(lowx, (m.f32(o + 0x54), m.polls - off, m.f32(o + 0x5C)))
    m.frame()
    n += 1
    log = m.dma_log(True)
    w = [x for x in log if x[0] and x[4] >= 100]
    lg = [x for x in log if x[4] >= 100 and not x[0]]
    if (w or lg) and len(big) < 5:
        print("vi", m.vi, "poll", m.polls - off, "timer", m.u32(T), "multi-row reads", len(lg), "writes", len(w), [tuple(map(hex, x[1:6])) for x in w[:2]])
    if w and pre is None:
        pre, post, big = old, m.rdram(), w
    t = m.u32(T)
    frozen, last = (frozen + 1 if t == last else 0), t
print("END", "stereo" if stereo else "headset", "vi", m.vi, "timer", last, "frozen", frozen, "level", m.s16(sym("gCurrLevelNum")), "sound mode", m.u8(sym("gSoundMode")), "lowest camera-space x (x, poll, z)", lowx)
if pre:
    A = big[0][1]
    rows = [A + 0x1FF8 * k for k in range(256)]
    print("rows", hex(rows[0]), "to", hex(rows[-1] + 0x1000), "changed bytes", sum(1 for a, b in zip(pre, post) if a != b))
    img = post[rows[100]:rows[100] + 0x1000]
    same = [k for k in range(256) if post[rows[k]:rows[k] + 0x1000] == img]
    print("rows equal to row 100:", len(same), "others", [k for k in range(256) if k not in same][:20])
    print("image colours", collections.Counter(img[i:i + 2].hex() for i in range(0, 4096, 2)).most_common(12))
    print("zero halfwords", sum(1 for i in range(0, 4096, 2) if img[i:i + 2] == b"\0\0"), "even halfwords", sum(1 for i in range(1, 4096, 2) if not img[i] & 1))
    hit = lambda a, b: sum(1 for r in rows for q in [max(0, min(b, r + 0x1000) - max(a, r))] if q)
    for name, a, b in (("vectors", 0, 0x400), ("depth buffer", 0x400, 0x25C00), ("main pool", 0x5C000, 0x1C1000), ("audio heap", 0x1CE000, 0x1FF200),
                       ("idle stack", 0x200600, 0x200E00), ("main stack", 0x200E00, 0x202E00), ("audio stack", 0x202E00, 0x204E00), ("game stack", 0x204E00, 0x206E00),
                       ("gfx pools", 0x207D00, 0x220DA0), ("audio globals", 0x220DA0, 0x226CC0), ("code", 0x246000, 0x33A580)):
        cov = sum(max(0, min(b, r + 0x1000) - max(a, r)) for r in rows)
        print(f"  {name:13s} {cov:7x} of {b - a:7x} bytes covered")
    img2 = m.rdram()
    for nme, t in THREADS.items():
        sp, pc, ra = (m.u32(t + o) for o in (0xF4, 0x11C, 0x104))
        inrow = any(r <= (sp & 0xFFFFFF) < r + 0x1000 for r in rows)
        print(f"  thread {nme:5s} state {m.u16(t + 0x10)} pc {pc:08x} {near(pc)} ra {ra:08x} sp {sp:08x} sp inside a row: {inrow} words {[f'{m.u32(sp + 4 * i):08x}' for i in range(6)] if sp >> 24 == 0x80 else ''}")
    print("faulted", hex(m.u32(sym("__osFaultedThread"))), "cpu pc", near(m.reg(32) & 0xFFFFFFFF), "rsp halted", m.rsp_reg(33), "vectors changed", pre[:0x400] != img2[:0x400])
    cur = m.u32(0x8038BE28)
    print("level script command pointer", hex(cur), "bytes there: before", pre[cur & 0xFFFFFF:][:16].hex(), "RDRAM now", img2[cur & 0xFFFFFF:][:16].hex(), "CPU view", m.read(cur, 16).hex(),
          "-> table entry", hex(m.u32(0x8038B8B8 + 4 * m.u8(cur))), near(m.u32(0x8038B8B8 + 4 * m.u8(cur))))
    g = THREADS["game"]
    print("game thread registers", {n: hex(m.u32(g + 0x20 + 8 * i + 4)) for i, n in enumerate("at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 gp sp s8 ra".split())}, "cause", hex(m.u32(g + 0x120)), "badvaddr", hex(m.u32(g + 0x124)))
    q = m.u32(g + 0xF4)
    print("return addresses on its stack", [near(m.u32(q + o)) for o in range(0, 0x120, 4) if 0x80246000 <= m.u32(q + o) < 0x8038B000 and m.u32(q + o) % 4 == 0][:14])

