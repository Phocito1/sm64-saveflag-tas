"""Read-only replay of a Mupen .m64 from power-on on the US ROM (headless ares core). Never writes game memory.

    python verify/replay_m64.py <file.m64> <offset> <log.txt>
offset > 0 inserts that many empty polls first; offset < 0 drops that many. One entry is used per controller poll.
Logs level changes, large speeds, far positions, and the first time each ending action appears.
"""
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from n64 import N64, sym  # noqa: E402

path, offset, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
raw = pathlib.Path(path).read_bytes()
assert raw[:4] == b"M64\x1a"
version, _, vis = struct.unpack_from("<III", raw, 4)
samples, start_type = struct.unpack_from("<IH", raw, 0x18)
assert start_type == 2, f"start type {start_type}, not power-on"
entries = list(struct.unpack_from(f">{(len(raw) - 0x400) // 4}I", raw, 0x400))  # the header count can be too small
entries = [0] * offset + entries if offset >= 0 else entries[-offset:]
last_input = max(i for i, v in enumerate(entries) if v)

m = N64()
m.movie(entries)
MARIO = sym("gMarioStates")
log = open(out, "w")


def say(text):
    print(text, file=log, flush=True)


say(f"{path} v{version} header VIs {vis} samples {samples} rom gameid {raw[0xC4:0xE4].split(bytes(1))[0]!r} "
    f"crc {raw[0xE4:0xE8].hex()} country {raw[0xE8:0xEA].hex()} offset {offset} last input poll {last_input}")
level = action = None
far = fast = False
stall = 0
credits = sym("gCurrCreditsEntry")
seen_credits = False
last_timer = 0
polls = -1
while m.vi < 24000:
    m.frame()
    if m.polls == polls:
        stall += 1
        if stall > 600:
            say(f"STALL no poll for 600 VIs at vi {m.vi}")
            break
        continue
    stall, polls = 0, m.polls
    lv, act = m.s16(sym("gCurrLevelNum")), m.u32(MARIO + 0x0C)
    x, y, z = (m.f32(MARIO + 0x3C + 4 * i) for i in range(3))
    v = m.f32(MARIO + 0x54)
    where = f"vi {m.vi:5d} poll {m.polls:5d} lvl {lv:2d} act {act:08x} pos ({x:.0f},{y:.0f},{z:.0f}) speed {v:.1f}"
    if lv != level:
        say("LEVEL  " + where)
        level = lv
    if (abs(x) > 32768 or abs(z) > 32768) != far:
        far = not far
        say(("FAR    " if far else "BACK   ") + where)
    if (abs(v) > 1000) != fast:
        fast = not fast
        say(("FAST   " if fast else "SLOW   ") + where)
    if act != action and act >> 0 in (0x00001302, 0x00001303, 0x00001304, 0x00001305, 0x00001306, 0x00001307, 0x00001308,
                                      0x00001319, 0x0000131F, 0x00001320, 0x00001909, 0x04001301):
        say("ACTION " + where)
    action = act
    if not seen_credits and m.u32(credits):
        seen_credits = True
        say(f"CREDITS gCurrCreditsEntry {m.u32(credits):08x} " + where)
        break
    if m.polls in (last_input, len(entries)):
        say("INPUT END " + where)
say(f"END vi {m.vi} poll {m.polls} level {level} action {action:08x} credits {seen_credits}")
