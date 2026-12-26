"""Read-only: dump per-poll state relative to the Castle Grounds load, to find where the headset splice diverges.
    python verify/splice_diff.py stereo|headset <log.txt> [menu_load]"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import m64lib  # noqa: E402
from n64 import N64, sym  # noqa: E402

mode, path = sys.argv[1:3]
k = int(sys.argv[3]) if len(sys.argv) > 3 else 230
e = m64lib.load() if mode == "stereo" else m64lib.headset(menu_load=k)
m = N64()
m.movie(e)
M, base = sym("gMarioStates"), None
out = open(path, "w")
while base is None or m.polls < base + 1690:
    p = m.polls
    m.frame()
    if m.polls == p:
        continue
    if base is None:
        if m.s16(sym("gCurrLevelNum")) != 16:
            continue
        base = m.polls
        print("BASE", base, "vi", m.vi, file=out)
    pos = " ".join(f"{m.u32(M + 0x3C + 4 * i):08x}" for i in range(3))
    cam = m.u32(M + 0x90)  # MarioState.area
    print(m.polls - base, f"act {m.u32(M + 12):08x} pos {pos} spd {m.f32(M + 0x54):.2f} yaw {m.u16(M + 0x2E):04x} "
          f"lakitu {' '.join(f'{m.u32(sym("gLakituState") + 0x8C + 4 * i):08x}' for i in range(3))} mode {m.u8(sym('gLakituState') + 0x30):02x} "
          f"sel {m.u16(sym('sSelectionFlags')) if 'sSelectionFlags' in ALL else 0:04x} dialog {m.s16(sym('gDialogID'))} in {e[m.polls]:08x}"
          if False else
          f"act {m.u32(M + 12):08x} pos {pos} yaw {m.u16(M + 0x2E):04x} cam {m.u32(sym('gLakituState') + 0x8C):08x} dialog {m.s16(sym('gDialogID'))} next {e[m.polls]:08x}",
          file=out)
