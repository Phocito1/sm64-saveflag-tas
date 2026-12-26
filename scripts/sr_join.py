"""S-19: full input list from a hit of sr_steer.py: menu head with idle polls + glitch tail + R held + the menu presses of stagesel_direct_1.json (S-11) as early as they work. The presses are timed from states (search), the result is controller input only.
    RF_HEAD=1.14 python scripts/sr_join.py <hits file:line> <out json> [phases, comma separated]"""
import json, os, sys
os.environ.setdefault("RF_HEAD", "1.14")
import cs_lib as S
from cs_lib import F, n64, sym
from sr_bases import PH
S.D = n64.ROOT / "runs/sr"; R, STAND, LV, FILE, T = S.R, 2188, sym("gCurrLevelNum"), sym("gCurrSaveFileNum"), sym("gGlobalTimer")
g, i = sys.argv[1].rsplit(":", 1); j = json.loads(open(g).readlines()[int(i)]); d = j["plan"]["plan"]["d"]; e = F.H0[:STAND] + [0] * d + F.H0[STAND:] + [int(v, 16) for v in j["tail"]]
ph = sys.argv[3].split(",") if len(sys.argv) > 3 else j["good"]; ref = [int(v, 16) for v in json.load(open(n64.ROOT / "runs/library/stagesel_direct_1.json"))["input"]]; press = [v & ~R for v in ref[2388:max(k for k, v in enumerate(ref) if v & ~R) + 1]]
print("presses", [hex(v) for v in press], "phases", ph, flush=True); c = S.Con(ph[0], True); w = S.Con(ph[0]); m = c.m; ph = ph[:int(os.environ.get("SR_PH", "1"))]; ok = {}
for s in ph:
    st = w.base(F.H0, STAND + 1, s); c.set(s); c.load(st); m.movie(e + [R] * 3000)
    while m.s16(FILE) != 4 and m.vi < 6500: m.frame()
    if m.s16(FILE) != 4: print(s, "no select"); continue
    p0, v0, q = m.polls, m.vi, c.save(); ok[s] = set()
    for k in (range(p0 - 5, p0 + 3) if s == ph[0] else range(min(ok[ph[0]] or [p0]), p0 + 3)):
        c.load(q); m.movie((e + [R] * 3000)[:k] + press + [0] * 3000); lv = None
        while m.vi < v0 + 200 and not lv: m.frame(); lv = m.vi if m.s16(LV) == 25 else None
        if not lv: continue
        m.frame(90); t = m.u32(T); m.frame(30)
        if m.u32(T) != t and m.s16(LV) == 25: ok[s].add(k)
    print(s, "select poll", p0, "vi", v0, "presses work from polls", sorted(ok[s]), flush=True)
both = set.intersection(*ok.values()) if ok else set(); print("common", sorted(both))
if both:
    k = min(both); f = (e + [R] * 3000)[:k] + press
    json.dump(dict(rom_sha1="9bef1128717f958171a4afac3ed78ee2bb4e86ce", start="power-on, blank EEPROM, no Expansion Pak", unit="one u32 per controller poll: buttons<<16 | x<<8 | y", setting="both interpreters, console sound model cm of S-16", polls=len(f), head=F.HTAG, idle_polls_at_2188=d, hit=sys.argv[1], menu_poll=k, ram_writes=0, input=[f"{v:08x}" for v in f]), open(sys.argv[2], "w")); print(sys.argv[2], "polls", len(f))
