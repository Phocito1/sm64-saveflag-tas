"""S-17: poll of the landing in Castle Grounds after a hit (level 16), and Mario's place.  RF_HEAD=3.36 python scripts/cs_land.py <ids> [setting]"""
import json, sys
import cs_lib as S
from cs_lib import D, F, sym
c = S.Con("cm0", True); s = sys.argv[2] if len(sys.argv) > 2 else "cm0"; st = c.base(F.H0, F.HEAD, s); c.set(s); m = c.m
r4 = json.load(open("runs/library/saveflag_rf4.json")); print({k: v for k, v in r4.items() if k != "input"}); e4 = [int(v, 16) for v in r4["input"]]
def run(e, name):
    c.load(st); m.movie(e); lv = []
    while m.polls < 2420 and m.vi < 5500:
        m.frame(); l = m.s16(sym("gCurrLevelNum"))
        if not lv or lv[-1][0] != l: lv.append((l, m.polls, m.vi))
    G = sym("gMarioStates"); print(name, lv, f"flags {m.u32(0x80207708):08x}", "at poll", m.polls, m.vi, [round(m.f32(G + 0x3C + 4 * i), 2) for i in range(3)], hex(m.u32(G + 12)), flush=True)
for i in sys.argv[1].split(","):
    a, b = i.split("_"); t = [int(v, 16) for v in json.loads(open(f"runs/rf/hits.{a}.jsonl").readlines()[int(b)])["tail"]]
    n = F.HEAD + len(t); run(F.H0 + t + e4[n:], i + f" tail ends {n}")