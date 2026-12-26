"""S-18: a hit of sv_steer.py -> full input list from power-on up to "The End" (level 25). The menu poll is measured from the state of cm0 (L2, building only); the product is a plain input list.
    RF_HEAD=1.14 python scripts/sv_join.py <hit file:line> <out json> [extra polls of safety, default 2]"""
import json, os, sys
os.environ.setdefault("RF_HEAD", "1.14")
import cs_lib as S
from cs_lib import F, n64, sym
import sv_lib
S.D = sv_lib.D; R = S.R; g, i = sys.argv[1].rsplit(":", 1); j = json.loads(open(g).readlines()[int(i)]); safe = int(sys.argv[3]) if len(sys.argv) > 3 else 2
d = j["plan"]["plan"]["d"]; HH = F.H0; e = HH[:2188] + [0] * d + HH[2188:] + [int(v, 16) for v in j["tail"]]; c = S.Con("cm0", True, 7); st = c.base(HH, 2189, "cm0"); c.set("cm0"); m = c.m; FILE, LV, T = sym("gCurrSaveFileNum"), sym("gCurrLevelNum"), sym("gGlobalTimer")
def run(e, stop, want):
    c.load(st); m.movie(e); v = m.vi
    while m.vi < stop:
        m.frame()
        if want(): return m.vi, m.polls
p = run(e + [R] * 6000, 6000, lambda: m.s16(FILE) == 4); assert p, "no menu"; print("menu at vi, poll", p, "tail ends at poll", len(e), flush=True)
best = None
for w in range(-2, 14):
    f = e + [R] * max(0, p[1] - len(e) - 3); f = f[:p[1] + w] + [0] * max(0, p[1] + w - len(f)) + [0x49000000, 0, 0x50000000]; a = run(f + [0] * 4000, 5900, lambda: m.s16(LV) == 25)
    if a:
        m.frame(400); t = m.u32(T); m.frame(30); ok = m.u32(T) != t and m.s16(LV) == 25; print("press at", p[1] + w, "level 25 at", a, "alive", ok, flush=True)
        if ok: best = p[1] + w; break
assert best is not None, "no way through the menu"
q = best + safe; f = e + [R] * max(0, p[1] - len(e) - 3); f = f[:q] + [0] * max(0, q - len(f)) + [0x49000000, 0, 0x50000000]
json.dump(dict(rom_sha1="9bef1128717f958171a4afac3ed78ee2bb4e86ce", start="power-on, blank EEPROM, no Expansion Pak", unit="one u32 per controller poll: buttons<<16 | x<<8 | y", setting="both interpreters, console sound model cm of S-16", polls=len(f), head=F.HTAG, idle_polls_at_2188=d, hit=sys.argv[1], ram_writes=0, input=[f"{v:08x}" for v in f]), open(sys.argv[2], "w")); print(sys.argv[2], "last input poll", len(f))
