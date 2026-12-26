"""RESEARCH ONLY (forced writes, L2). Zero bytes over code: zeros are NOPs, so a cleared stretch can slide into a warp.

    python scripts/pay_zero.py one            zeros at 0x8024AEE8+0xF0 (initiate_delayed_warp), interpreter and recompiler
    python scripts/pay_zero.py scan <k> <n>   part k of n: every aligned start in level_update.o and level_script.o, lengths below
"""
import sys
from pay_lib import *
from pay_more import watch
from pay_targets import CR, W

LENS = (0x8, 0x10, 0x20, 0x40, 0x80, 0xF0, 0x120)


def one():
    m = castle(extra=60)
    s = m.save()
    for rec in (False, True):
        for w in range(6):
            m.load(s)
            m.recompiler(cpu=rec, rsp=True)
            m.frame(w)
            rawbytes(m, 0x8024AEE8, bytes(0xF0))
            m.frame(8)
            if not rec:
                m.recompiler(cpu=True, rsp=True)
            print("recompiler" if rec else "interpreter", "wait", w, watch(m, 700), obs(m)["mode"], flush=True)


def scan(k, n):
    m = castle(extra=60)
    s = m.save()
    # which words of the two objects are executed in one idle frame pair
    lo, hi = sym("level_control_timer"), sym("lvl_play_the_end_screen_sound")
    lo2, hi2 = 0x8037E1A0, 0x8037E1A0 + 0x24F0
    todo = [(a, l) for a in list(range(lo & ~7, hi, 8)) + list(range(lo2, hi2, 8)) for l in LENS]
    tally = {}
    for i, (a, l) in enumerate(todo):
        if i % n != k:
            continue
        m.load(s)
        rawbytes(m, a, bytes(l))
        r = None
        for _ in range(12):
            m.frame(2)
            act, mode = m.u32(M + 0xC), m.u16(0x8033B238)
            if m.u32(CR) == sym("sCreditsSequence") or act in (0x1918, 0x131A, 0x1909):
                r = "CREDITS"
                break
            if mode == 4 and m.u16(W) == 0xFFFF:
                r = "THE_END"
                break
        if r is None:
            r = "changed level/act" if (m.s16(sym("gCurrLevelNum")), m.u32(M + 0xC)) != (16, 0x0C400201) else "nothing"
        tally[r] = tally.get(r, 0) + 1
        if r != "nothing":
            print(r, f"start {a:08x} len {l:#x}", obs(m), flush=True)
    print("part", k, "of", n, "trials", sum(tally.values()), tally)


if __name__ == "__main__":
    one() if sys.argv[1] == "one" else scan(int(sys.argv[2]), int(sys.argv[3]))
