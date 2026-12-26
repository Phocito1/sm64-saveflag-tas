"""Joins runs/pair_hit_2.json (input-only write into the save flags, game comes back after a long stand-still) to the N-07 route.
Building uses save states inside one process (search only). NO RAM WRITE anywhere. The result is a plain input list that must be replayed from power-on
with ext_review_route.py <log> <movie> none.
    python verify/ext_review_build.py <json with tail> <out movie> """
import json
import sys
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from route_lib import *  # noqa: E402,F403
import route_play as RP  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
e = m64lib.headset()[:2249] + [int(v, 16) for v in json.load(open(src))["tail"]]
mv = e + [R << 16] * 2000
p = Play()
m = p.m
for name in ("w32", "w16", "w8"):            # make sure nothing on the way writes RAM
    def stop(*a, _n=name):
        raise RuntimeError("RAM write attempted: " + _n)
    setattr(m, name, stop)
m.movie(mv)
while m.polls < 2300:
    m.frame()
t0 = m.vi
while (p.lvl, p.area) != (16, 1):
    m.frame()
    if m.vi - t0 > 9000:
        raise SystemExit("never back at Castle Grounds " + p.info())
print("grounds", p.info(), flush=True)
p.log = mv[:m.polls]
for _ in range(8):
    p.step(0)
flags = m.u32(0x80207708)
print("after 8 polls", p.info(), "flags", f"{flags:08x}", "stars", m.s16(M + 0xAA), flush=True)
block = m.read(0x80207700, 0x38)
n = sum(bin(block[12 + i] & 0x7F).count("1") for i in range(25)) + bin(flags >> 24 & 0x7F).count("1")
print("counted stars", n, "moat drained", bool(flags & 0x200), flush=True)
res = "FINISHED"
try:
    (RP.dry_moat if flags & 0x200 else RP.wet_moat)(p)
    RP.grounds(p)
    RP.lobby(p)
    RP.upstairs(p, n)
    RP.finish(p)
except Dead as x:
    res = f"FAILED {x}"
print("RESULT", res, p.info(), flush=True)
pathlib.Path(out).write_text(json.dumps(dict(rom_sha1="9bef1128717f958171a4afac3ed78ee2bb4e86ce", start="power-on, blank EEPROM, no Expansion Pak",
    unit="one u32 per controller poll: buttons<<16 | x<<8 | y", polls=len(p.log), result=res, source=src, ram_writes=0, input=[f"{v:08x}" for v in p.log])))
