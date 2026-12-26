"""Skeptic replay of the N-07 demo from POWER-ON with own code (nothing from route_*.py). One optional RAM write: the junk.
    python verify/ext_review_route.py <log> <movie json | baseline> <none | file | seed:N | hex:BYTES> [address hex]
file = the bytes and address stored in the movie. seed:N = random.Random(N).randbytes(32), unselected. Junk goes in after the first video frame
that contains an oversized RSP DMA, which this script finds itself. Milestones are game state only."""
import json
import pathlib
import random
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import rsp_vk  # noqa: E402,F401
import m64lib  # noqa: E402
from n64 import N64, sym  # noqa: E402

log, src, what = open(sys.argv[1], "w"), sys.argv[2], sys.argv[3]
if src == "baseline":
    e, fw = m64lib.headset(), None
else:
    d = json.load(open(src))
    e, fw = [int(v, 16) for v in d["input"]], d.get("forced_write")
addr = int(sys.argv[4], 16) if len(sys.argv) > 4 else fw["address"] if fw else 0x207700
junk = None if what == "none" else bytes.fromhex(fw["bytes"]) if what == "file" else random.Random(int(what[5:])).randbytes(32) if what.startswith("seed:") else bytes.fromhex(what[4:])
last = max(i for i, v in enumerate(e) if v) + 1
G = sym("gMarioStates")
LV, AR, T, CR = sym("gCurrLevelNum"), sym("gCurrAreaIndex"), sym("gGlobalTimer"), sym("gCurrCreditsEntry")
m = N64()
m.movie(e)
m.dma_log(True)


def say(*a):
    print("vi", m.vi, "poll", m.polls, "timer", m.u32(T), "L%d.%d" % (m.s16(LV), m.s16(AR)), "act %08x" % m.u32(G + 12),
          "pos", *(round(m.f32(G + 0x3C + 4 * i)) for i in range(3)), "stars", m.s16(G + 0xAA), "flags %08x |" % m.u32(0x80207708), *a, file=log, flush=True)


say("movie", src, "junk", junk.hex() if junk else None, "at", hex(addr), "entries", len(e), "last nonzero entry", last, "sha", d["rom_sha1"] if src != "baseline" else "")
where, act, polls, writes, big, first, credit, idle, big_after = None, None, 0, 0, 0, None, None, 0, 0
while m.vi < 26000:
    m.frame()
    n = sum(1 for x in m.dma_log(True) if x[4])
    big += n
    if n and first is None:
        first = m.vi
        say("first oversized DMA")
        if junk:
            for i in range(0, 32, 4):
                m.w32(0xA0000000 + addr + i, int.from_bytes(junk[i:i + 4], "big"))
            writes += 1
            say("JUNK FORCED (L2)")
    idle = 0 if m.polls != polls else idle + 1
    if idle > 6000:
        say("no controller poll for 6000 VI, stop")
        break
    polls = m.polls
    k = m.s16(LV), m.s16(AR)
    if k != where:
        where = k
        say("level")
    a = m.u32(G + 12)
    if a != act and a in (0x1909, 0x132E, 0x132F, 0x1331, 0x20001305, 0x20001306, 0x1300, 0x00020449, 0x00021312):
        say("action")
    act = a
    if polls == last and not idle:
        say("last input")
    if m.u32(CR) and not credit:
        credit = m.vi
        say("CREDITS")
        m_end = m.vi + 600
    if credit and m.vi > m_end or polls > len(e) + 900 and not credit:
        break
say("END oversized", big, "forced writes", writes, "credits", credit)
