"""CPU and RSP INTERPRETERS (copy of s07_play.py). S-07: play one input list from POWER-ON in a fresh process, input only: no save state, no RAM write, no breakpoint. Real pictures (vk build).
    python scripts/s07_play.py <movie.json> <out.txt> [video frames after the far step, default 1200] [stereo]
Prints Mario and his camera-space place around the far step, the first long RSP DMAs, level changes, and changes of the save block."""
import json, sys, time
import rsp_vk  # noqa: F401
from n64 import N64, sym
from tas import MARIO

j = json.load(open(sys.argv[1]))
e, far = [int(v, 16) for v in j["input"]], j["far"]
out, watch = open(sys.argv[2], "w"), int(sys.argv[3]) if len(sys.argv) > 3 else 1200
if "stereo" in sys.argv:
    import su_lib
    e = [int(v, 16) for v in json.load(open(su_lib.ROOT / sys.argv[sys.argv.index("stereo") + 1]))["input"]][:224] + e[224:]
m, T, LV = N64(recompiler=False), sym("gGlobalTimer"), sym("gCurrLevelNum")
m.movie(e + [0x00100000] * 9000)


def say(*a):
    print(*a, file=out, flush=True)


t0, lv, old = time.time(), None, -1
while m.polls < far - 8:
    m.frame()
    if m.s16(LV) != lv:
        lv = m.s16(LV)
        say("level", lv, "vi", m.vi, "poll", m.polls)
m.dma_log(True)
save, end, longs, first, last, since, gap = m.rdram(0x207700, 0x70), None, {}, None, m.u32(T), m.vi, 0
while end is None or m.vi < end:
    m.frame()
    if m.polls != old and m.polls <= far + 6:
        old = m.polls
        mo, fl = m.u32(MARIO + 0x88), m.u32(MARIO + 0x68)
        say(old, "vi", m.vi, f"act {m.u32(MARIO + 12):08x}", "p", [round(m.f32(MARIO + 0x3C + 4 * i)) for i in range(3)], "v", round(m.f32(MARIO + 0x54)), "yaw", m.s16(MARIO + 0x2E), "floor", round(m.f32(MARIO + 0x70)),
            "type", hex(m.u16(fl)) if fl else None, "camera space", [round(m.f32(mo + 0x54 + 4 * i)) for i in range(3)], "warp", hex(m.u16(sym("sDelayedWarpOp"))), m.u16(sym("sDelayedWarpTimer")))
    if m.polls >= far and end is None:
        end = m.vi + watch
    for x in m.dma_log(True):
        if x[4]:
            q = longs.setdefault(x[7], [hex(x[1]), hex(x[2]), x[3] + 8, x[4], m.vi, 0])
            q[5] += 1
            if first is None:
                first = m.vi
                say("FIRST LONG DMA vi", m.vi, "poll", m.polls)
    if m.s16(LV) != lv:
        lv = m.s16(LV)
        say("level", lv, "vi", m.vi, "poll", m.polls)
    s = m.rdram(0x207700, 0x70)
    if s != save:
        say("save block changed vi", m.vi, "flags", hex(m.u32(0x80207708)))
        save = s
    t = m.u32(T)
    if t != last:
        gap, last, since = max(gap, m.vi - since), t, m.vi
say("END vi", m.vi, "derail", first, "tasks with long dma", len(longs), list(longs.values())[:4], "moving", m.vi - since < 40, "longest stand-still", max(gap, m.vi - since), "sound mode", m.u8(sym("gSoundMode")), "s", round(time.time() - t0))

