"""S-10, RESEARCH ONLY (forced writes, L2). Real junk (runs/bs/pool.json) over sBowserHealth (0x803305F6 = health in the last fight) in run v3, from a state just before Bowser 3 loads.
    python scripts/bs_bowser.py base | junk <n>"""
import pickle, json, sys, random
from bs_lib import *
n64.DLL = ROOT / "external/n64headless/libn64.dll"
O = ROOT / "runs/bs"; HP = 0x3305F6
s, e = pickle.load(open(O / "v3_5040.pkl", "rb"))
m = N64(); m.load(s); m.movie(e)
while m.vi < 8770: m.frame()
st = m.save(); print("state", m.vi, obs(m))
POOL, BH = sym("gObjectPool"), None
def bowser():
    beh = [m.u32(POOL + i * 0x260 + 0x20C) for i in range(240)]
    return beh
def watch(vi, show=False):
    q, seen = None, []
    while m.vi < vi:
        m.frame()
        lo = [i for i in range(240) if m.s16(POOL + i * 0x260 + 0x74) and m.u32(POOL + i * 0x260 + 0x20C) == BEH] if BEH else []
        h = [(m.u32(POOL + i * 0x260 + 0x184), m.u32(POOL + i * 0x260 + 0x14C)) for i in lo]
        o = (m.s16(LV), h, m.u32(G + 12) == 0x1909)
        if o != q:
            q = o; seen.append((m.vi, o))
            if show: print(m.vi, o, flush=True)
        if o[2]: break
    return seen
SEG = m.u32(sym("sSegmentTable") + 0x13 * 4)
BEH = 0x80000000 | (SEG + (sym("bhvBowser") & 0xFFFFFF)) if "bhvBowser" in n64.symbols() else 0
print("segment", hex(SEG), "bhvBowser", hex(BEH))
if sys.argv[1] == "base":
    watch(11100, True); sys.exit()
pool = [bytes.fromhex(x) for x in json.load(open(O / "pool.json"))]
rng, n = random.Random(3), int(sys.argv[2])
out = open(O / "bowser2.jsonl", "a")
for i in range(n):
    a = 0x3305D8 + 8 * (i % 2); d = rng.choice(pool)
    m.load(st); m.movie(e); force(m, a, d); v = m.rdram(HP, 1)[0]
    t = m.u32(T); w = watch(11100)
    al = m.u32(T)
    r = dict(a=hex(a), data=d.hex(), health=v, first=[x for x in w if x[1][1]][:14], last=w[-3:], star=w[-1][1][2], vi=m.vi, timer=al)
    out.write(json.dumps(r) + "\n"); out.flush(); print(hex(a), "health byte", v, "end", w[-2:], "timer", al, flush=True)

