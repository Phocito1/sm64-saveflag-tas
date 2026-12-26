"""Play a Mupen .m64 (one sample per controller poll) from power-on in the headless console and log level changes.

    python scripts/stale_m64.py [skip] [max_level_changes]
skip: polls to drop from (positive) or neutral polls to add before (negative) the movie."""
import struct
import sys

from stale_lib import *

raw = (ROOT / "external/movies/us-1key-2016/Super Mario 64 (U) 1key.m64").read_bytes()
print("magic", raw[:4], "version", struct.unpack_from("<I", raw, 4)[0], "vis", struct.unpack_from("<I", raw, 12)[0],
      "samples", struct.unpack_from("<I", raw, 24)[0], "start type", struct.unpack_from("<H", raw, 28)[0],
      "rom name", raw[196:228].rstrip(b"\0"), "crc", hex(struct.unpack_from("<I", raw, 228)[0]))
n = struct.unpack_from("<I", raw, 24)[0]
data = [int.from_bytes(raw[0x400 + 4 * i:0x404 + 4 * i], "big") for i in range((len(raw) - 0x400) // 4)]
skip = int(sys.argv[1]) if len(sys.argv) > 1 else 0
lim = int(sys.argv[2]) if len(sys.argv) > 2 else 4
data = data[skip:] if skip >= 0 else [0] * -skip + data
print("first non-zero sample", next((i for i, v in enumerate(data) if v), None), "entries", len(data))
m = N64()
m.movie(data)
last, ch, act = None, 0, None
M = sym("gMarioStates")
for i in range(16500):
    m.frame()
    lv = m.s16(sym("gCurrLevelNum"))
    a = m.u32(M + 12)
    if lv != last:
        last = lv
        ch += 1
        print(f"vi {m.vi} poll {m.polls} timer {m.u32(sym('gGlobalTimer'))} level {lv} pos "
              f"{[round(m.f32(M + 0x3C + 4 * j)) for j in range(3)]}", flush=True)
        if ch > lim:
            break
    if i % 600 == 0:
        print(f"   vi {m.vi} poll {m.polls} lvl {lv} act {a:08x} pos {[round(m.f32(M + 0x3C + 4 * j)) for j in range(3)]} spd {m.f32(M + 0x54):.1f}")

