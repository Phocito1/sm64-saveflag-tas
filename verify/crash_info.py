"""Read-only: replay a hit from power-on; log per-poll geometry and Mario sounds, then report a faulted thread if any.
    python verify/crash_info.py stereo|headset <hit.jsonl> <line> <log.txt> [first_poll]"""
import bisect
import json
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import m64lib  # noqa: E402
from n64 import N64, sym, symbols  # noqa: E402

mode, hitfile, line, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), open(sys.argv[4], "w")
first = int(sys.argv[5]) if len(sys.argv) > 5 else 2398
entries, shift = (m64lib.load(), 0) if mode == "stereo" else (m64lib.headset(), 59)
hit = json.loads(open(hitfile).read().splitlines()[line])
entries = entries[:hit["first"] + shift] + [int(v, 16) for v in hit["tail"]]
names = sorted((v, k) for k, v in symbols().items() if 0x80200000 <= v < 0x80400000)
keys = [v for v, _ in names]


def name(a):
    i = bisect.bisect_right(keys, a) - 1
    return f"{a:08x} {names[i][1]}+{a - names[i][0]:x}" if i >= 0 else f"{a:08x}"


m = N64()
m.movie(entries)
while m.polls < first + shift:
    m.frame()
m.recompiler(cpu=False, rsp=True)
M, PAN, PLAY = sym("gMarioStates"), sym("note_set_vel_pan_reverb"), sym("play_sound")
pans, sounds = [], []


def hook(pc):
    if pc & 0x1FFFFFFF == PAN & 0x1FFFFFFF:
        pans.append(struct.unpack(">f", struct.pack(">I", m.reg(6) & 0xFFFFFFFF))[0])
    else:
        sounds.append((m.reg(4) & 0xFFFFFFFF, m.reg(5) & 0xFFFFFFFF))


m.on_cpu([PAN, PLAY], hook)
frozen, timer = 0, -1
while frozen < 40 and m.polls - shift < hit["first"] + len(hit["tail"]) + 5:
    p = m.polls
    m.frame()
    t = m.u32(sym("gGlobalTimer"))
    frozen = frozen + 1 if t == timer else 0
    timer = t
    if m.polls == p:
        continue
    o = m.u32(sym("gMarioObject"))
    c = [m.f32(o + 0x54 + 4 * i) for i in range(3)]
    x, y, z = (m.f32(M + 0x3C + 4 * i) for i in range(3))
    snd = [f"{s:08x}" for s, a in sounds if a == o + 0x54]
    print(f"poll {m.polls - shift} act {m.u32(M + 12):08x} mario ({x:.0f},{y:.0f},{z:.0f}) spd {m.f32(M + 0x54):.0f} "
          f"camspace ({c[0]:.0f},{c[1]:.0f},{c[2]:.0f}) pans {min(pans, default=9):.2f}..{max(pans, default=9):.2f} "
          f"in {entries[p] if p < len(entries) else 0:08x} mario sounds {snd}", file=out, flush=True)
    pans.clear()
    sounds.clear()
print(f"frozen {frozen} at vi {m.vi} poll {m.polls - shift}", file=out)
# osThread: next 0, pri 4, queue 8, tlnext c, state 10, flags 12, id 14, fp 18, context 20 (sp f0-, ra 100, sr 118, pc 11c, cause 120, badvaddr 124, fpcsr 12c)
th = m.u32(sym("__osFaultedThread"))
print("faulted thread", hex(th), file=out)
for label, t in (("faulted", th), ("game loop", sym("gGameLoopThread")), ("sound", sym("gSoundThread"))):
    if t:
        print(f"{label}: state {m.u16(t + 0x10):x} flags {m.u16(t + 0x12):x} id {m.u32(t + 0x14)} pc {name(m.u32(t + 0x11C))} "
              f"ra {name(m.u32(t + 0x104))} cause {m.u32(t + 0x120):08x} bad {m.u32(t + 0x124):08x} fpcsr {m.u32(t + 0x12C):08x}", file=out)
print("cpu pc", name(m.reg(32) & 0xFFFFFFFF), "rsp pc", hex(m.rsp_reg(32)), "halted", m.rsp_reg(33), file=out)
