"""Skeptic review of S-06 and S-07: play one input list from POWER-ON in a fresh process, every machine-changing call blocked, real pictures (vk build).
Based on verify/aw_review_play.py. New: fixed end frame (so a stop without a long DMA ends too), Mario and his camera-space place per poll, list end, first writes.
    python verify/sh_review_play.py <out.txt> <movie.json> [end=10300] [set=2311:00140000,..] [opt=interp|expansion|cpuinterp|rspinterp] [trace=2296-2306] [menu=<json>:<n>:<skip>] [full]
menu: replace the first <skip> entries by the first <n> entries of another list (stereo control). Entry p = value the game gets when the poll counter becomes p."""
import hashlib
import json
import pathlib
import sys
import time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import rsp_vk  # noqa: E402,F401
from n64 import N64, sym  # noqa: E402

out, src = sys.argv[1:3]
o = dict(a.split("=", 1) if "=" in a else (a, "1") for a in sys.argv[3:])
opt, END = o.get("opt", ""), int(o.get("end", 24000 if "full" in o else 10300))
e = [int(v, 16) for v in json.load(open(src))["input"]]
n = len(e)
for q in filter(None, o.get("set", "").split(",")):
    p, v = q.split(":")
    while len(e) < int(p):
        e.append(0x00100000)
    e[int(p) - 1] = int(v, 16)
if "menu" in o:
    f, a, b = o["menu"].split("|")
    if f == "m64":
        import m64lib
        e = m64lib.load()[:int(a)] + e[int(b):]
    else:
        e = [int(v, 16) for v in json.load(open(f))["input"]][:int(a)] + e[int(b):]
e += [0x00100000 if n < 3000 else 0] * 9000
m = N64(recompiler=opt != "interp", expansion=opt == "expansion")
if opt in ("cpuinterp", "rspinterp"):
    m.recompiler(opt != "cpuinterp", opt != "rspinterp")


def blocked(*a, **k):
    raise RuntimeError("something other than controller input was attempted")


for name in ("w32", "w16", "w8", "wf32", "set_reg", "set_freg", "load", "save", "on_cpu", "on_rsp"):
    setattr(m, name, blocked)
m.movie(e)
T, G, LV, AR, CR = map(sym, ("gGlobalTimer", "gMarioStates", "gCurrLevelNum", "gCurrAreaIndex", "gCurrCreditsEntry"))
tr = [int(v) for v in o["trace"].split("-")] if "trace" in o else [0, -1]
log, t0 = open(out + ".part", "w"), time.time()


def say(*a):
    print(*a, file=log, flush=True)


say("args", sys.argv[2:], "polls in file", n, "sha1 of the list", hashlib.sha1(json.dumps(e).encode()).hexdigest()[:12])
tasks, stops, levels, flags, first, last, since, star, lv, seen, on, pic, fb = {}, [], [], [], None, 0, 0, None, None, -1, False, None, b""
while m.vi < END:
    if not on and m.polls >= 2200:
        m.dma_log(True)
        on = True
    if on and first is None:
        fb = m.rdram(0x3B5000 + 640 * 186, 640 * 20)
    m.frame()
    if on:
        for x in m.dma_log(True):
            if x[4]:
                t = tasks.setdefault(x[7], dict(vi=m.vi, poll=m.polls, first=[hex(q) for q in x[:5]], n=0, w=[]))
                t["n"] += 1
                if first is None:
                    first, pic = m.vi, hashlib.md5(fb).hexdigest()[:8]
            if x[0] and x[7] in tasks and len(tasks[x[7]]["w"]) < 6 and not 0x1C1000 <= x[1] < 0x201000:
                tasks[x[7]]["w"].append([hex(x[1]), x[3] + 8, x[4] + 1])
    t, f, k, a = m.u32(T), m.rdram(0x2076F0, 0x50), (m.s16(LV), m.s16(AR)), m.u32(G + 12)
    if m.polls != seen and tr[0] <= m.polls <= tr[1]:
        mo = m.u32(G + 0x88)
        say("poll", m.polls, "vi", m.vi, "level", k[0], f"act {a:08x}", "pos", [round(m.f32(G + 0x3C + 4 * i)) for i in range(3)], "v", round(m.f32(G + 0x54)), "yaw", m.s16(G + 0x2E),
            "camera space", [round(m.f32(mo + 0x54 + 4 * i)) for i in range(3)] if mo else None, "warp", hex(m.u16(sym("sDelayedWarpOp"))), m.u16(sym("sDelayedWarpTimer")))
    seen = m.polls
    if t != last:
        if m.vi - since >= 10 and m.vi > 1000:
            stops.append((since, m.vi - since, last))
        last, since = t, m.vi
    if k != lv:
        lv = k
        levels.append((*k, m.vi, m.polls))
    if m.vi > 1000 and (not flags or flags[-1][1] != f.hex()):
        flags.append((m.vi, f.hex()))
    if a == 0x1909 and star is None:
        star = m.vi
    if "full" in o and m.u32(CR):
        break
say("RESULT " + json.dumps(dict(name=pathlib.Path(out).stem, derail=first, pic=pic, alive=m.vi - since < 40, still=m.vi - since, stops=[s for s in stops if s[0] > 4900][:8], flags=[(v, h[:16], h[48:64]) for v, h in flags if v > 4800][:6],
                                flagword=f"{m.u32(0x80207708):08x}", tasks=list(tasks.values())[:4], ntasks=len(tasks), levels=levels, star=star, credits=bool(m.u32(CR)), end_vi=m.vi, end_poll=m.polls,
                                sound=m.u8(sym("gSoundMode")), seconds=round(time.time() - t0))))
log.close()
pathlib.Path(out + ".part").rename(out)
