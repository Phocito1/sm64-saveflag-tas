"""Replay a VCUtM trigger movie from power-on. No memory writes, no save states. Two cores settings, two sound modes.

    python search/mov_verify.py <runs/movie.json> headset|stereo <log.txt> [first movie poll]
headset: the file as it is. stereo: the public movie without our menu route, with the same changed tail from movie poll
2191 on (59 polls earlier). Logs bad note pans, long RSP DMAs (count > 0, the derail signature of H-0001) and, when the
game stops, the faulted CPU thread and whether the RSP is still busy.
"""
import struct
import sys
from mov_common import *
import m64lib

SHIFT, CHANGED = 59, 2190
path, mode, logf = sys.argv[1], sys.argv[2], open(sys.argv[3], "w")
first = int(sys.argv[4]) if len(sys.argv) > 4 else 2230
e = Tas.load_movie(ROOT / path)
shift = SHIFT
if mode == "stereo":
    e, shift = m64lib.load()[:CHANGED] + e[CHANGED + SHIFT:], 0
end = len(e)
e = e + [e[-1]] * 400          # keep holding R so the camera stays in the real map


def say(s):
    print(s, file=logf, flush=True)


def fault(m):
    th = m.u32(sym("__osFaultedThread"))
    if not th:
        return "no faulted thread"
    pc = m.u32(th + 0x11C)
    a, n = max((a, n) for n, a in symbols().items() if a <= pc)
    return f"faulted thread {m.u32(th + 0x14)} pc {n}+{pc - a:x} cause {m.u32(th + 0x120):08x} fpcsr {m.u32(th + 0x12C):08x}"


m = N64()
m.movie(e)
while m.polls < first + shift:
    m.frame()
say(f"{path} {mode}: vi {m.vi} movie poll {m.polls - shift} sound mode {m.u8(sym('gSoundMode'))} level {m.s16(sym('gCurrLevelNum'))}")
m.recompiler(cpu=False, rsp=True)
pans = []
m.on_cpu([sym("note_set_vel_pan_reverb")],
         lambda pc: pans.append(struct.unpack(">f", struct.pack(">I", m.reg(6) & 0xFFFFFFFF))[0]))
m.dma_log(True)
bad_all, longs_all, stuck, last, tasks, first_bad, first_long = [], 0, 0, -1, 0, None, None
while m.polls < end + 30 and stuck < 60:
    m.frame()
    stuck = stuck + 1 if m.polls == last else 0
    last = m.polls
    bad = [round(p, 3) for p in pans if p <= -0.1]
    longs = [d for d in m.dma_log(True) if d[4]]
    bad_all += bad
    longs_all += len(longs)
    if bad and first_bad is None:
        first_bad = m.vi
    if longs and first_long is None:
        first_long = m.vi
    if bad or longs or stuck == 0 and m.polls >= end - 6:
        o = m.u32(MARIO + 0x88)
        say(f"vi {m.vi} poll {m.polls - shift} lvl {m.s16(sym('gCurrLevelNum'))} act {m.u32(MARIO + 12):08x} "
            f"mario ({m.f32(MARIO + 0x3C):.0f},{m.f32(MARIO + 0x40):.0f},{m.f32(MARIO + 0x44):.0f}) camera space "
            f"({m.f32(o + 0x54):.0f},{m.f32(o + 0x5C):.0f}) notes {len(pans)} bad {len(bad)} {sorted(set(bad))[:4]} "
            f"long {[(('W' if d[0] else 'R'), hex(d[1]), hex(d[2]), hex(d[3]), d[4], d[5]) for d in longs[:2]]} n {len(longs)}")
    pans.clear()
say(f"SUMMARY {mode} bad notes {len(bad_all)} pans {sorted(set(bad_all))[:6]} first bad vi {first_bad} long DMAs {longs_all} "
    f"first vi {first_long} | {'STOPPED' if stuck >= 60 else 'running'} at vi {m.vi} poll {m.polls - shift} | {fault(m)}")
