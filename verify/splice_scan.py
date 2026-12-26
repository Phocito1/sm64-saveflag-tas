"""Read-only: does the headset splice at this menu length still reach VCUtM (level 18)?
    python verify/splice_scan.py <menu_load> <log.txt>"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import m64lib  # noqa: E402
from n64 import N64, sym  # noqa: E402

k = int(sys.argv[1])
e = m64lib.headset(menu_load=k)
m = N64()
m.movie(e)
level, M, ctl = 0, sym("gMarioStates"), None
rows = []
while m.polls < 2300 + k - 171:
    p = m.polls
    m.frame()
    if m.polls == p:
        continue
    lv, act = m.s16(sym("gCurrLevelNum")), m.u32(M + 12)
    if lv != level:
        rows.append(f"lvl {lv} poll {m.polls} vi {m.vi}")
        level = lv
    if ctl is None and act not in (0, 0x04001301):
        ctl = m.polls
        rows.append(f"control poll {ctl} act {act:08x}")
print(k, "sound", m.u8(sym("gSoundMode")), "; ".join(rows), file=open(sys.argv[2], "w"))
