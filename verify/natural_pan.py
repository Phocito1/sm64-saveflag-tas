"""Read-only test: does input-only parallel universe movement give notes a bad pan, and does the RSP derail?

    python verify/natural_pan.py stereo|headset <first_poll> <last_poll> <log.txt> [hit.jsonl [line]]
Plays the public US 1 Key movie (rcombs' resync, TASVideos user file 37135408704300908) from power-on. "headset" puts
our menu detour in front. A hit file from search/moat_left.py replaces the inputs from its "first" poll on. Polls are counted in the original movie. No game memory is written and no state is loaded.
"""
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import m64lib  # noqa: E402
from n64 import N64, sym  # noqa: E402

mode, first, last = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
out = open(sys.argv[4], "w")
entries, shift = (m64lib.load(), 0) if mode == "stereo" else (m64lib.headset(), 59)
if len(sys.argv) > 5:
    import json
    hit = json.loads(open(sys.argv[5]).read().splitlines()[int(sys.argv[6]) if len(sys.argv) > 6 else 0])
    entries = entries[:hit['first'] + shift] + [int(v, 16) for v in hit['tail']]
MARIO, LAKITU = sym("gMarioStates"), sym("gLakituState")


def say(t):
    print(t, file=out, flush=True)


m = N64()
m.movie(entries)
while m.polls < first + shift:
    m.frame()
say(f"{mode}: vi {m.vi} poll {m.polls} (movie {m.polls - shift}) sound mode {m.u8(sym('gSoundMode'))} level {m.s16(sym('gCurrLevelNum'))}")
m.recompiler(cpu=False, rsp=True)
pans = []


def f32(r):
    return struct.unpack(">f", struct.pack(">I", m.reg(r) & 0xFFFFFFFF))[0]


m.on_cpu([sym("note_set_vel_pan_reverb")], lambda pc: pans.append((f32(6), f32(5), m.reg(4) & 0xFFFFFFFF)))
m.dma_log(True)
bad_total = notes_total = long_total = 0
low = 9.0
timer, frozen, poll, first_bad = -1, 0, -1, None
while (m.polls < last + shift) and frozen < 90:
    m.frame()
    log = m.dma_log(True)
    longs = [e for e in log if e[4]]
    lowmem = [e for e in log if e[0] and e[1] < 0x1CE000]
    long_total += len(longs)
    t = m.u32(sym("gGlobalTimer"))
    frozen = frozen + 1 if t == timer else 0
    timer = t
    bad = [p for p in pans if int(p[0] * 10) < 0 or p[0] >= 12.8]
    notes_total += len(pans)
    bad_total += len(bad)
    if pans:
        low = min(low, min(p[0] for p in pans))
    if bad and first_bad is None:
        first_bad = m.polls - shift
    if bad or longs or lowmem or m.polls % 20 == 0 and m.polls != poll:
        x, y, z = (m.f32(MARIO + 0x3C + 4 * i) for i in range(3))
        cam = [m.f32(LAKITU + 0x8C + 4 * i) for i in range(3)]
        say(f"vi {m.vi} poll {m.polls - shift} lvl {m.s16(sym('gCurrLevelNum'))} act {m.u32(MARIO + 12):08x} mario ({x:.0f},{y:.0f},{z:.0f}) "
            f"cam ({cam[0]:.0f},{cam[1]:.0f},{cam[2]:.0f}) notes {len(pans)} bad {len(bad)} "
            f"pan {[round(p[0], 2) for p in (bad or pans)[:4]]} long {len(longs)} lowwrites {[(hex(e[1]), hex(e[2]), e[3]) for e in lowmem[:3]]}")
    poll = m.polls
    pans.clear()
say(f"SUMMARY {mode} notes {notes_total} bad {bad_total} lowest pan {low:.3f} first bad poll {first_bad} "
    f"long DMAs {long_total} frozen {frozen} end vi {m.vi} poll {m.polls - shift} level {m.s16(sym('gCurrLevelNum'))}")
