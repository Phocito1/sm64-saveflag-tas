"""Critic's own check, read-only: replay a trigger movie from power-on, in headset and with the same inputs in stereo.
No memory writes, no state loads. The only register access is reading the pan argument in a CPU hook (option "pans").

    python verify/crit_trigger.py <movie.json | entry N of mov_vc_trigger_list> <plain|vk> <headset|stereoN> <pans|nohook> <log>
stereoN: only menu polls 151 to 181 differ (cursor stops on Stereo after N polls), everything from poll 182 on is identical.
"""
import json
import struct
import sys

sys.path.insert(0, r"C:\data\N64\scripts")
which, build, mode, hook, logf = sys.argv[1:6]
if build == "vk":
    import rsp_vk  # noqa: F401,E402
import m64lib  # noqa: E402
from n64 import N64, ROOT, sym  # noqa: E402
from tas import Tas  # noqa: E402

out = open(logf, "w")


def say(*a):
    print(*a, file=out, flush=True)


if which.isdigit():
    t = json.loads((ROOT / "runs/mov_vc_trigger_list.json").read_text())["triggers"][int(which)]
    e = m64lib.headset()[:2249] + [int(v, 16) for v in t["tail"]]
else:
    e = Tas.load_movie(ROOT / which)
orig = list(e)
if mode.startswith("stereo"):
    n = int(mode[6:])
    for p in range(151, 170):
        k = p - 151
        e[p] = (0x80000000 if k >= n and p % 2 == 0 else 0) | (0x88 if k < n else 0) << 8 | (0x78 if k < 3 else 0)
    for p in range(170, 182):
        k = p - 170
        e[p] = (0x88 if k < 12 - n else 0) << 8 | (0x78 if k < 3 else 0)
diff = [i for i in range(len(e)) if e[i] != orig[i]]
say(which, build, mode, "polls", len(e), "polls changed against the movie", (len(diff), min(diff), max(diff)) if diff else 0)

m = N64()
m.movie(e + [0x00100000] * 3000)
M, T = sym("gMarioStates"), sym("gGlobalTimer")
while m.polls < 2249:                       # the first poll that differs from the public movie
    m.frame()
say("vi", m.vi, "poll", m.polls, "sound mode", m.u8(sym("gSoundMode")), "level", m.s16(sym("gCurrLevelNum")), "timer", m.u32(T),
    "pos", [round(m.f32(M + 0x3C + 4 * k), 1) for k in range(3)])
pans = []
if hook == "pans":
    m.recompiler(cpu=False, rsp=True)
    m.on_cpu([sym("note_set_vel_pan_reverb")], lambda pc: pans.append(struct.unpack(">f", struct.pack(">I", m.reg(6) & 0xFFFFFFFF))[0]))
m.dma_log(True)
nbad = nlong = 0
low, first_bad, first_long, last, stall, worst, lost = 9.0, None, None, -1, 0, 0, None
end = None
while True:
    m.frame()
    longs = [d for d in m.dma_log(True) if d[4]]
    bad = [p for p in pans if p <= -0.1]
    if pans:
        low = min(low, min(pans))
    nbad += len(bad)
    nlong += len(longs)
    if bad and not first_bad:
        first_bad = (m.vi, m.polls)
    if longs and not first_long:
        first_long = (m.vi, m.polls)
    if bad or longs and nlong < 60:
        o = m.u32(M + 0x88)
        say("vi", m.vi, "poll", m.polls, "timer", m.u32(T), "camera space x z", round(m.f32(o + 0x54)), round(m.f32(o + 0x5C)), "pans <= -0.1:", len(bad),
            [round(p, 3) for p in sorted(set(bad))[:3]], "counted DMAs", len(longs), [("W" if d[0] else "R", hex(d[1]), hex(d[2]), hex(d[3]), d[4], hex(d[5]), "pc", hex(d[6]), "task", d[7]) for d in longs[:2]])
    pans.clear()
    t = m.u32(T)
    stall = stall + 1 if t == last else 0
    worst, last = max(worst, stall), t
    if hook == "pans" and end is None and m.polls >= len(e) - 5:
        m.on_cpu([], None)
        m.recompiler(cpu=True, rsp=True)
    if end is None and m.polls >= len(e):
        end = m.vi
    if stall > 120 or end and m.vi > end + 600:
        break
say("SUMMARY", which, build, mode, hook, "| bad pans", nbad, "lowest pan", round(low, 4), "first", first_bad, "| counted RSP DMAs", nlong, "first", first_long,
    "|", "FROZEN" if stall > 120 else "RUNNING", "timer", last, "vi", m.vi, "level", m.s16(sym("gCurrLevelNum")), "act %08x" % m.u32(M + 12))
