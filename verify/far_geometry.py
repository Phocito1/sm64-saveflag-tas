"""Read-only: while Mario is far away in the US 1 Key movie, log his camera-space position, the pan the game's formula
gives for it, the extreme note pans, and the sounds he requests.
    python verify/far_geometry.py <first_poll> <last_poll> <log.txt>"""
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import m64lib  # noqa: E402
from n64 import N64, sym  # noqa: E402

first, last = int(sys.argv[1]), int(sys.argv[2])
out = open(sys.argv[3], "w")
m = N64()
m.movie(m64lib.load())
while m.polls < first:
    m.frame()
m.recompiler(cpu=False, rsp=True)
M, PAN, PLAY = sym("gMarioStates"), sym("note_set_vel_pan_reverb"), sym("play_sound")
pans, sounds = [], []
RA = 31


def hook(pc):
    if pc & 0x1FFFFFFF == PAN & 0x1FFFFFFF:
        pans.append(struct.unpack(">f", struct.pack(">I", m.reg(6) & 0xFFFFFFFF))[0])
    else:
        a = m.reg(5) & 0xFFFFFFFF
        sounds.append((m.reg(4) & 0xFFFFFFFF, a))


m.on_cpu([PAN, PLAY], hook)


def pan_of(x, z):
    ax, az = min(abs(x), 22000), min(abs(z), 22000)
    if x == 0 and z == 0:
        return .5
    if x >= 0 and ax >= az:
        return 1 - (44000 - ax) / (3 * (44000 - az))
    if x < 0 and ax > az:
        return (44000 - ax) / (3 * (44000 - az))
    return .5 + x / (6 * az)


while m.polls < last:
    p = m.polls
    m.frame()
    if m.polls == p:
        continue
    o = m.u32(sym("gMarioObject"))
    c = [m.f32(o + 0x54 + 4 * i) for i in range(3)]
    x, y, z = (m.f32(M + 0x3C + 4 * i) for i in range(3))
    cam = [m.f32(sym("gLakituState") + 0x8C + 4 * i) for i in range(3)]
    foc = [m.f32(sym("gLakituState") + 0x80 + 4 * i) for i in range(3)]
    snd = [(f"{s:08x}", "mario" if a == o + 0x54 else f"{a:08x}") for s, a in sounds]
    print(f"poll {m.polls} lvl {m.s16(sym('gCurrLevelNum'))} act {m.u32(M + 12):08x} mario ({x:.0f},{y:.0f},{z:.0f}) "
          f"spd {m.f32(M + 0x54):.0f} camspace ({c[0]:.0f},{c[1]:.0f},{c[2]:.0f}) formula pan {pan_of(c[0], c[2]):.2f} "
          f"notes {len(pans)} min {min(pans, default=0):.2f} max {max(pans, default=0):.2f} cam {tuple(map(round, cam))} foc {tuple(map(round, foc))} sounds {snd}",
          file=out, flush=True)
    pans.clear()
    sounds.clear()
