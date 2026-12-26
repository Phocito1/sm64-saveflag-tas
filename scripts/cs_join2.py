"""S-17: full input list for a hit of cs_steer2.py: menu head with idle polls at 2188 + glitch tail + stored route, shifted to the new landing poll (level 16), which is measured here from a base state.
    python scripts/cs_join2.py <hit file:line> <route json> <out json> [setting] [stereo]"""
import hashlib, json, os, sys
import cs_lib as S, rf_menu
from cs_lib import sym
g, i = sys.argv[1].rsplit(":", 1); j = json.loads(open(g).readlines()[int(i)]); s = sys.argv[4] if len(sys.argv) > 4 else "cm0"
hd = j["head"]; a, b = (hd[0], hd[1:]) if "." not in hd else hd.split("."); H = rf_menu.make(int(a), int(b))[:2243]
d = j["plan"]["plan"]["d"]; t = [int(v, 16) for v in j["tail"]]; e = H[:2188] + [0] * d + H[2188:] + t
def land(st, e, at):
    c.load(st); m = c.m; m.movie(e); L = []; v = m.vi
    while m.polls < at + 260 and m.vi < v + 1500:
        m.frame(); l = m.s16(sym("gCurrLevelNum"))
        if not L or L[-1][0] != l: L.append((l, m.polls, m.vi))
        if l == 16: break
    return L, f"{m.u32(0x80207708):08x}"
c = S.Con(s, True); st = c.base(H, 2189, s); c.set(s); R0 = [int(v, 16) for v in json.load(open(sys.argv[2]))["input"]]; L, fl = land(st, e + R0[len(e) - d:], len(e)); print("delay", d, "tail ends", len(e), L, "flags", fl, flush=True)
assert L[-1][0] == 16, "no landing"
p = L[-1][1]; r = json.load(open(sys.argv[2])); R = [int(v, 16) for v in r["input"]]; k = p - 2386; n = len(e)
f = e + R[n - k:] if n - k >= 0 else None
print("landing poll", p, "shift", k, "route inputs before the old landing that are used:", [f"{v:08x}" for v in R[n - k:2386] if v][:10])
json.dump(dict(rom_sha1=r["rom_sha1"], start=r["start"], unit=r["unit"], setting="both interpreters, console sound model cm of S-16", polls=len(f), head=hd, idle_polls_at_2188=d, hit=sys.argv[1], route=sys.argv[2], route_landing_poll=2386, landing_poll=p, ram_writes=0, input=[f"{v:08x}" for v in f]), open(sys.argv[3], "w"))
print(sys.argv[3], len(f), "last input poll", max(q for q, v in enumerate(f) if v) + 1)