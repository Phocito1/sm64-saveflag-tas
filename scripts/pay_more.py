"""RESEARCH ONLY (forced writes, L2). Follow-up payload tests. Usage: python scripts/pay_more.py <test> [args]

  end <case>      which screen a case of pay_targets.py really ends on (level script command + VI), no input
  inside          same writes from Castle Inside (reached with a forced warp)
  junk <k>        how much junk around 0x8033B250 the write survives (part k of 4)
  tlb             32 bytes at physical 0 (TLB refill vector) plus a forced TLB miss
  cache           residency of the target lines at RSP task start and end, idle and moving
"""
import json
import random
import sys
from pay_lib import *
from pay_targets import CASES, CR, MID, W, WD, at, special

END_CMD = "03040001050800000e000044"    # SLEEP(1), JUMP(level_ending_entry + 17): the last loop of the game
CUR = 0x8038BE28


def script_cmd(m):
    p = m.u32(CUR)
    return m.read(p, 12).hex() if 0x80000000 <= p < 0x80400000 else "?"


def watch(m, vis):
    """Run without input. Return VIs to: ending cutscene, end screen, hang."""
    t0, out, prev, still = m.vi, {}, None, 0
    for _ in range(vis):
        m.frame()
        a = m.u32(M + 0xC)
        if a in (0x1918, 0x131A, 0x1909):
            out.setdefault(f"act{a:x}", m.vi - t0)
        if script_cmd(m) == END_CMD:
            out["the_end"] = m.vi - t0
            break
        gt = m.u32(sym("gGlobalTimer"))
        still = still + 1 if gt == prev else 0
        prev = gt
        if still > 200:
            out["hang"] = m.vi - t0 - 200
            break
    out["cred"] = f"{m.u32(CR):08x}"
    return out


def t_end(name):
    when, writes, vis = CASES[name]
    m = castle(extra=60)
    if isinstance(writes, str):
        writes = special(m, writes)
    fn = lambda: [raw64(m, a, v) for a, v in writes]
    fn() if when == "vi" else at(m, MID, fn)
    print(name, watch(m, 18000 if name == "op17" else 4000), "final cmd", script_cmd(m), "polls after write need no input")


def t_inside():
    m = castle(extra=60)
    at(m, MID, lambda: raw64(m, WD, 0x0106011F_00000000))
    m.frame(200)
    print("arrived", obs(m))
    s = m.save()
    for name, w in dict(op17=[(W, 0x17_0001_0000)], op15=[(W, 0x15_0001_0000)], act1909=[(M + 8, 0x1909)],
                        act131a=[(M + 8, 0x131A)]).items():
        m.load(s)
        for a, v in w:
            raw64(m, a, v)
        print("inside", name, watch(m, 2500), obs(m), flush=True)


SPANS = [(8, 0), (16, 0), (24, 0), (0x40, 0), (0xD8, 0), (0xE0, 0), (0, 8), (0, 0x10), (0, 0x18), (0, 0x20), (0, 0x40),
         (0, 0x100), (0, 0x260), (0, 0x680), (8, 8), (0x18, 0x18)]


def t_junk(k):
    m = castle(extra=60)
    s = m.save()
    rng = random.Random(1000 + k)
    for i, (b, f) in enumerate(SPANS):
        if i % 4 != k:
            continue
        res = []
        for kind in ["zero", "ff"] + ["rand"] * 6:
            m.load(s)
            fill = lambda n: bytes(n) if kind == "zero" else b"\xff" * n if kind == "ff" else rng.randbytes(n)
            rawbytes(m, W - b, fill(b) + bytes.fromhex("0000001700010000") + fill(f))
            r = watch(m, 420)
            res.append((kind, "ok" if "act1918" in r and "hang" not in r else "hang" if "hang" in r else "none"))
        print(f"junk before {b:#x} after {f:#x}:", *[f"{a}={c}" for a, c in res], flush=True)


def t_tlb():
    """8 instructions for the vector: store the two halfwords, step EPC over the fault, eret."""
    code = [0x3C1A8034, 0x241B0017, 0xA75BB252, 0xA75BB254, 0x401B7000, 0x277B0004, 0x409B7000, 0x42000018]
    m = castle(extra=60)
    print("vector before", rd(m, 0, 32).hex())
    s = m.save()
    for label, words in (("control: miss, vector untouched", None), ("miss, 32 bytes replaced", code)):
        m.load(s)
        if words:
            rawbytes(m, 0x80000000, b"".join(w.to_bytes(4, "big") for w in words))
        at(m, MID, lambda: raw64(m, CR, 0x00000010_00000000 | int.from_bytes(rd(m, CR + 4, 4), "big")))
        # gCurrCreditsEntry = 0x10 alone does nothing; op 0x18 dereferences it (address 0x24)
        raw64(m, W, 0x18_0001_0000)
        r = watch(m, 1200)
        print(label, r, obs(m), flush=True)


def t_cache():
    lines = {"sDelayedWarpOp": W, "sWarpDest": WD, "sCurrPlayMode": 0x8033B238, "mario.action": M + 8,
             "gCurrCreditsEntry": CR, "sCurrentCmd": CUR, "CALL_LOOP cmd": 0x800FA838}
    m = castle(extra=60)
    rng = random.Random(7)
    pts = {"start": sym("osSpTaskStartGo"), "end": sym("handle_sp_complete")}
    cnt = {}
    rev = {v: k for k, v in pts.items()}

    def hook(pc):
        w = rev.get(pc | 0x80000000)
        if not w:
            return
        for n, a in lines.items():
            c = cnt.setdefault((mode, w, n), [0, 0, 0])
            c[0] += 1
            if resident(m, a):
                c[1] += 1
                c[2] += m.read(a & ~15, 16) != rd(m, a & ~15, 16)
    for mode in ("idle", "moving"):
        m.recompiler(cpu=False, rsp=True)
        m.on_cpu(list(pts.values()), hook)
        for i in range(120):
            if mode == "moving":
                m.pad(rng.choice([0, 0x8000, 0x2000, 0x4000]), rng.randint(-80, 80), rng.randint(-80, 80))
            m.frame(2)
    for (mode, w, n), (t, r, d) in sorted(cnt.items()):
        print(f"{mode:7s} task {w:5s} {n:18s} samples {t:4d} resident {r:4d} differs from RDRAM {d}")


if __name__ == "__main__":
    a = sys.argv[1]
    dict(end=lambda: t_end(sys.argv[2]), inside=t_inside, junk=lambda: t_junk(int(sys.argv[2])), tlb=t_tlb, cache=t_cache)[a]()
