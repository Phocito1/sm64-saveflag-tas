"""S-02 stage 0: from power-on to the first poll back at Castle Grounds (landing in the moat). Dumps runs/route/rs_<name>.state (building only).
    python scripts/rs_land.py hit <hit json with tail or saveflag_run_fast json> <name>              input only, no RAM write
    python scripts/rs_land.py forced <name> <addr hex> <hex bytes | seed:N>        survivor k 0 and the junk forced at the derail (one RAM write: L2)"""
import sys
from route_lib import *


def start_input(src):
    """Input list up to the landing for a hit file. tail = polls from 2249 on (N-06); else a full input list, cut later at the landing."""
    d = json.load(open(src))
    if "tail" in d:
        return m64lib.headset()[:2249] + [int(v, 16) if isinstance(v, str) else v for v in d["tail"]]
    return [int(v, 16) for v in d["input"]]


def land(mv, junk=None, addr=None, limit=9000):
    """Returns (Play at the landing, info). No RAM write unless junk is given."""
    p = Play(); m = p.m
    mv = mv + [R << 16] * 2500
    m.movie(mv)
    while m.polls < 2240: m.frame()
    if junk: m.dma_log(True)
    done = None; last = m.vi; polls = m.polls; still = 0; still_at = None
    while (p.lvl, p.area) != (16, 1) or m.polls < 2300:
        m.frame()
        if m.polls != polls:
            if m.vi - last > still: still, still_at = m.vi - last, polls
            polls, last = m.polls, m.vi
        if junk and not done and any(d[4] for d in m.dma_log(True)):
            done = m.vi, m.polls
            for i in range(0, 32, 4): m.w32(0xA0000000 + addr + i, int.from_bytes(junk[i:i + 4], "big"))
        if m.vi - last > limit: raise Dead("never back at Castle Grounds " + p.info())
    if junk: m.dma_log(False)
    p.log = mv[:m.polls]
    return p, dict(vi=m.vi, poll=m.polls, forced=done, still_vi=still, still_poll=still_at)


def count(p):
    """What the game itself will count: flags word, stars, moat bit. Read only."""
    f = p.m.read(0x80207700, 0x38)
    flags = int.from_bytes(f[8:12], "big")
    n = sum(bin(f[12 + i] & 0x7F).count("1") for i in range(25)) + bin(flags >> 24 & 0x7F).count("1")
    return flags, n, bool(flags & 0x200)


if __name__ == "__main__":
    kind = sys.argv[1]
    if kind == "hit":
        p, i = land(start_input(sys.argv[2])); name = sys.argv[3]
    else:
        name, addr, b = sys.argv[2], int(sys.argv[3], 16), sys.argv[4]
        b = random.Random(int(b[5:])).randbytes(32) if b.startswith("seed:") else bytes.fromhex(b)
        p, i = land(survivor(0), b, addr); i.update(junk=b.hex(), addr=addr)
    flags, n, moat = count(p)
    i.update(flags=f"{flags:08x}", stars=n, drained=moat, source=" ".join(sys.argv[1:]))
    p.dump("rs_" + name)
    (n64.ROOT / f"runs/rs/land_{name}.json").write_text(json.dumps(i))
    print(p.info(), json.dumps(i))
