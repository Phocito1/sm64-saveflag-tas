"""Skeptic: play one input list from POWER-ON with every machine-changing call blocked (as in replay_inputonly.py), real pictures, own code.
Logs the oversized DMA tasks, every stand-still of 10 or more video frames, flag changes, levels, and (option) page hashes of RAM at given polls.
    python verify/aw_review_play.py <out.txt> <movie.json> [watch=5200] [set=2311:00140000,2312:..] [opt=interp|expansion|cpuinterp|rspinterp] [pages=2400,3000,..] [pad=00100000] [full]
full = play to the credits; otherwise stop <watch> video frames after the first derail, or 60 polls after the list when nothing derails.
Entry p = value the game gets when the poll counter becomes p (input[p - 1])."""
import hashlib
import json
import pathlib
import sys
import time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import rsp_vk  # noqa: E402,F401
from n64 import N64, sym  # noqa: E402
out, src = sys.argv[1:3]
o = dict(a.split("=", 1) if "=" in a else (a, "1") for a in sys.argv[3:])
watch, opt = int(o.get("watch", 5200)), o.get("opt", "")
j = json.load(open(src))
e = [int(v, 16) for v in j["input"]]
short = len(e) < 3000
n = len(e)
e += [int(o.get("pad", "00100000" if short else "0"), 16)] * 9000
for q in filter(None, o.get("set", "").split(",")):
    p, v = q.split(":")
    e[int(p) - 1] = int(v, 16)
m = N64(recompiler=opt != "interp", expansion=opt == "expansion")
if opt in ("cpuinterp", "rspinterp"):
    m.recompiler(opt != "cpuinterp", opt != "rspinterp")


def blocked(*a, **k):
    raise RuntimeError("something other than controller input was attempted")


for name in ("w32", "w16", "w8", "wf32", "set_reg", "set_freg", "load", "save", "on_cpu", "on_rsp"):
    setattr(m, name, blocked)
m.movie(e)
T, G, LV, AR, CR = map(sym, ("gGlobalTimer", "gMarioStates", "gCurrLevelNum", "gCurrAreaIndex", "gCurrCreditsEntry"))
pages, t0 = [int(v) for v in o.get("pages", "").split(",") if v], time.time()
log = open(out + ".part", "w")


def say(*a):
    print(*a, file=log, flush=True)


say("args", sys.argv[2:], "polls in file", n)
tasks, stops, levels, flags, first, last, since, star, lv = {}, [], [], [], None, m.u32(T), 0, None, None
hashes = {}
while True:
    if not m.polls or m.polls >= 2200:
        m.dma_log(True) if m.polls == 2200 else None
    m.frame()
    if m.polls > 2200:
        for x in m.dma_log(True):
            if x[4]:
                t = tasks.setdefault(x[7], dict(vi=m.vi, poll=m.polls, first=[hex(q) for q in x[:5]], n=0, w=[]))
                t["n"] += 1
                first = first or m.vi
            if x[0] and x[7] in tasks and len(tasks[x[7]]["w"]) < 6:
                tasks[x[7]]["w"].append([hex(x[1]), x[3] + 8, x[4]])
    t, f, k, a = m.u32(T), m.rdram(0x2076F0, 0x50), (m.s16(LV), m.s16(AR)), m.u32(G + 12)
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
    if m.polls in pages and m.polls not in hashes:
        r = m.rdram()
        hashes[m.polls] = [hashlib.md5(r[i:i + 0x100]).hexdigest()[:6] for i in range(0, 0x400000, 0x100)]
    if "full" in o:
        if m.u32(CR) or m.polls > n + 300 or m.vi - since > 6000 and m.vi > 1000 or m.vi > 20000:
            break
    elif first is None and m.polls > n + 60 and short or first is None and not short and m.polls > 2360:
        break
    elif first and m.vi > first + watch:
        break
alive = m.vi - since < 40
gaps = [s for s in stops if first and s[0] >= first - 2]
say("RESULT " + json.dumps(dict(name=pathlib.Path(out).stem, derail=first, alive=alive, still=m.vi - since, stops=gaps[:8], flags=[(v, h[:16], h[32:64]) for v, h in flags][:6], flagword=f"{m.u32(0x80207708):08x}",
                                tasks=[(k, v) for k, v in list(tasks.items())[:5]], ntasks=len(tasks), levels=levels, star=star, credits=bool(m.u32(CR)), end_vi=m.vi, end_poll=m.polls, sound=m.u8(sym("gSoundMode")),
                                seconds=round(time.time() - t0))))
log.close()
if hashes:
    pathlib.Path(out + ".pages.json").write_text(json.dumps(hashes))
pathlib.Path(out + ".part").rename(out)
