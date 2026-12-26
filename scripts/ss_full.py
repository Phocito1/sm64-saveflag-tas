"""S-11, RESEARCH ONLY (ONE FORCED WRITE, L2): the whole thing from power-on with real pictures: v3's start, a forced real 32-byte junk block at 0x32D588 after the derail, then input only.
    python scripts/ss_full.py make <out list>                          list from the best end of ss_fight.py
    python scripts/ss_full.py play <list> <log> <block|none> [vi of the write 5012] [picture prefix]"""
import hashlib, json, pickle, sys, pathlib
import n64
from n64 import N64, sym, ROOT
if sys.argv[1] == "make":
    b = pickle.load(open(ROOT / "runs/ss/f7.best.pkl", "rb"))[0]
    q = [f"{v:08x}" for v in b["inp"]] + ["00000000"] * 3
    json.dump(dict(note="S-11, needs ONE FORCED WRITE of gDebugLevelSelect after the derail: not a run", input=q), open(sys.argv[2], "w")); print(len(q), b["vi"], b["poll"]); sys.exit()
n64.DLL = ROOT / "external/n64headless_vk/libn64.dll"
from rsp_vk import png
e = [int(v, 16) for v in json.load(open(sys.argv[2]))["input"]]; out = open(sys.argv[3], "w"); blk = sys.argv[4]
at = int(sys.argv[5]) if len(sys.argv) > 5 else 5012; pre = sys.argv[6] if len(sys.argv) > 6 else None
last_in = max(i for i, v in enumerate(e) if v) + 1
m = N64(); m.movie(e + [0] * 4000); G, T, CR, LV, AR = map(sym, ("gMarioStates", "gGlobalTimer", "gCurrCreditsEntry", "gCurrLevelNum", "gCurrAreaIndex"))
def say(x): print("vi", m.vi, "poll", m.polls, "timer", m.u32(T), "level", m.s16(LV), m.s16(AR), "act", hex(m.u32(G + 12)), "stars", m.s16(G + 0xAA), "caps", hex(m.u32(G + 4)), x, file=out, flush=True)
def shot(t):
    if pre:
        w, h, px = m.image(); r = bytearray(w * h * 3); r[0::3], r[1::3], r[2::3] = px[2::4], px[1::4], px[0::4]; png(f"{pre}_{t}.png", w, h, bytes(r))
lv = act = cr = None; done = False; t = -1; since = 0; pics = {}
while m.vi < 20000:
    m.frame()
    if m.vi == at and blk != "none":
        d = bytes.fromhex(blk)
        for i in range(0, len(d), 4): m.w32(0xA032D588 + i, int.from_bytes(d[i:i + 4], "big"))
        say("FORCED WRITE " + blk)
    if m.vi in pics: shot(pics[m.vi])
    x = m.u32(T)
    if x != t: t, since = x, m.vi
    if m.vi - since > 600: say("STOPS"); break
    k = (m.s16(LV), m.s16(AR))
    if k != lv: lv = k; say("level"); pics[m.vi + 60] = f"{k[0]}_{k[1]}_{m.vi}"
    a = m.u32(G + 12)
    if a == 0x1909 and act != a: say("GRAND STAR"); pics[m.vi + 120] = "grandstar"
    act = a
    if m.polls >= last_in and not done: done = True; say("LAST INPUT")
    if m.u32(CR) and not cr: cr = m.vi; say("CREDITS"); pics[m.vi + 300] = "credits"
    if done and "li" not in globals(): li = m.vi; pics[li + 40] = "li40"; pics[li + 300] = "li300"; pics[li + 700] = "li700"
    if cr and m.vi > cr + 400 or not cr and m.polls > len(e) + 1200: break
say("END")
