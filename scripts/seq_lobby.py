"""Compare Mario and camera right after the lobby load: movie (poll 5107) against Exit Course from VCUtM. Read only.

    python scripts/seq_lobby.py <movie|exit> [shift]
"""
import sys

from n64 import A, N64, pad
from seq_lib import M, S, base_entries

e, m = base_entries(), N64()
if sys.argv[1] == "movie":
    m.movie(e)
    while m.polls < 5107:
        m.frame()
else:
    m.movie(e[:2136] + [0, 0, pad(A)] + [0] * 400)
    while S(m).level != 6:
        m.frame()
    while S(m).mode:
        m.frame()
    p = m.polls
    m.movie([0] * p + e[5107 + int(sys.argv[2]):])
last = -1
for i in range(70):
    while m.polls == last:
        m.frame()
    last = m.polls
    x, y, z = (m.f32(M + 0x3C + 4 * k) for k in range(3))
    print(i, m.polls, f"act {m.u32(M + 12):08x} ({x:.0f},{y:.0f},{z:.0f}) v {m.f32(M + 0x54):.1f} yaw {m.u16(M + 0x2E):04x} want {m.u16(M + 0x24):04x} "
          f"stick {m.f32(M + 0x20):.0f}")
