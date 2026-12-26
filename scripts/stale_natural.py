"""INPUT ONLY from power-on, no writes (L3). The US 1 key .m64 of 2016 enters VCUtM through the pipe; add one C-left.

    python scripts/stale_natural.py
For each candidate poll, press C-left on that poll only (save states are used to branch; the best case is then replayed
from power-on in one go and saved as runs/stale_vcutm_crash.json)."""
import json
import sys

from stale_lib import *

raw = (ROOT / "external/movies/us-1key-2016/Super Mario 64 (U) 1key.m64").read_bytes()
data = [int.from_bytes(raw[0x400 + 4 * i:0x404 + 4 * i], "big") for i in range(2400)]
CL = 0x0002 << 16
GT = sym("gGlobalTimer")
M = sym("gMarioStates")


def show(m):
    stale = m.u32(TABLE + 4 * 0x37)
    print("  vi", m.vi, "poll", m.polls, "timer", m.u32(GT), "level", m.s16(sym("gCurrLevelNum")), "slot", hex(stale), owner(m, stale),
          "|", node(m, stale))


def run(m, press, to_poll, vis=400):
    d = list(data)
    for p in press:
        d[p] |= CL
    m.movie(d)
    last, still = None, 0
    while m.polls < to_poll and still < 90:
        m.frame()
        t = m.u32(GT)
        still = still + 1 if t == last else 0
        last = t
    return still >= 90


if __name__ == "__main__":
    m = N64()
    m.movie(data)
    while m.polls < 1845:
        m.frame()
    show(m)
    s = m.save()
    hits = []
    for p in range(1846, 1866):
        m.load(s)
        hung = run(m, [p], 1885)
        print("C-left on poll", p, "->", "HANG" if hung else "runs on", "timer", m.u32(GT), "vi", m.vi, "level", m.s16(sym("gCurrLevelNum")), flush=True)
        if hung:
            hits.append(p)
            show(m)
    print("hits", hits)
    if hits:
        p = hits[0]
        d = data[:1885]
        d[p] |= CL
        (ROOT / "runs/stale_vcutm_crash.json").write_text(json.dumps(
            {"rom_sha1": "9bef1128717f958171a4afac3ed78ee2bb4e86ce", "start": "power-on, blank EEPROM",
             "unit": "one u32 per controller poll: buttons<<16 | x<<8 | y", "polls": len(d),
             "note": f"first {len(d)} samples of external/movies/us-1key-2016 with C-left added on poll {p}; hangs the RSP on VCUtM entry",
             "input": [f"{v:08x}" for v in d]}))
