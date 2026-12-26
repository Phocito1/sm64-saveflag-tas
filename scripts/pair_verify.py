"""N-06 step 6: one input list from POWER-ON in a fresh process, real pictures, no state loads, no RAM writes, no hooks.
    python scripts/pair_verify.py <hit.json> <headset|stereo12> <log>       stereo12 = only menu polls 151 to 181 differ (as in verify/crit_trigger.py)
Logs the odd DMAs, every write into the save block, the block before and after, and whether the game still runs 900 video frames later."""
import json
import sys
import rsp_vk  # noqa: F401
import m64lib
from n64 import N64, sym

R = 0x00100000


def entries(tail, mode):
    e = m64lib.headset()[:2249] + [int(v, 16) for v in tail]
    if mode.startswith("stereo"):
        n = int(mode[6:])
        for p in range(151, 170):
            k = p - 151
            e[p] = (0x80000000 if k >= n and p % 2 == 0 else 0) | (0x88 if k < n else 0) << 8 | (0x78 if k < 3 else 0)
        for p in range(170, 182):
            k = p - 170
            e[p] = (0x88 if k < 12 - n else 0) << 8 | (0x78 if k < 3 else 0)
    return e


if __name__ == "__main__":
    tail, mode, out = json.load(open(sys.argv[1]))["tail"], sys.argv[2], open(sys.argv[3], "a")
    e = entries(tail, mode)
    m = N64()
    m.movie(e + [R] * 3000)
    while m.polls < len(e) - 20:
        m.frame()
    m.dma_log(True)
    T, block, first, bad, last, still = sym("gGlobalTimer"), m.rdram(0x2076F0, 0x40), None, {}, -1, 0
    print("mode", mode, "sound mode", m.u8(sym("gSoundMode")), "block before", block.hex(), file=out)
    while first is None and m.polls < len(e) + 30 or first is not None and m.vi < first + 900:
        m.frame()
        for x in m.dma_log(True):
            if x[4]:
                bad.setdefault(x[7], len(bad))
                if first is None:
                    first = m.vi
                    print("first odd DMA vi", m.vi, "poll", m.polls, [hex(q) for q in x], file=out)
            if x[0] and x[1] < 0x207730 and x[1] + (x[3] + 8) * (x[4] + 1) > 0x2076F0 and x[7] in bad:
                print("WRITE", hex(x[1]), x[3] + 8, "rows", x[4] + 1, "derailed task", bad[x[7]], "vi", m.vi, file=out)
        now = m.rdram(0x2076F0, 0x40)
        if now != block:
            print("block changed vi", m.vi, now.hex(), "flags (CPU view)", f"{m.u32(0x80207708):08x}", file=out)
            block = now
        t = m.u32(T)
        still, last = (still + 1 if t == last else 0), t
        if still > 120:
            print("game stopped, timer", t, "vi", m.vi, file=out)
            break
    print("END vi", m.vi, "level", m.s16(sym("gCurrLevelNum")), "timer", m.u32(T), "running", still < 5, "derailed tasks", len(bad), "flags", f"{m.u32(0x80207708):08x}", file=out, flush=True)
