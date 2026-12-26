"""How long does the game really stand still after a hit, and does it come back? From POWER-ON, input only, no RAM write, no hook.
    python verify/ext_review_freeze.py <json with "tail"> <log> [cap in video frames, default 9000] [interp = interpreters instead of recompilers] [expansion = 8 MB]
Prints every stand-still of 10 or more video frames, the oversized reads of the stuck task (first, last, count), and the state 600 frames after the last one."""
import json
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import rsp_vk  # noqa: E402,F401
import m64lib  # noqa: E402
from n64 import N64, sym  # noqa: E402

j, log, cap = json.load(open(sys.argv[1])), open(sys.argv[2], "w"), int(sys.argv[3]) if len(sys.argv) > 3 else 9000
e = m64lib.headset()[:2249] + [int(v, 16) for v in j["tail"]]
m, T, LV = N64(recompiler="interp" not in sys.argv, expansion="expansion" in sys.argv), sym("gGlobalTimer"), sym("gCurrLevelNum")
m.movie(e + [0x00100000] * 9000)
while m.polls < len(e) - 20:
    m.frame()
print('poll', m.polls, 'at vi', m.vi, 'args', sys.argv[3:], file=log, flush=True)
m.dma_log(True)
first, tasks, last, since, stops = None, {}, m.u32(T), m.vi, []
while first is None and m.polls < len(e) + 30 or first is not None and m.vi < first + cap:
    m.frame()
    for x in m.dma_log(True):
        if x[4]:
            t = tasks.setdefault(x[7], dict(n=0, first=x, vi=m.vi))
            t["n"] += 1
            t["last"], t["vi2"] = x, m.vi
            first = first or m.vi
    t = m.u32(T)
    if t != last:
        if m.vi - since >= 10 and first:
            stops.append((since, m.vi, last))
            print("stood still from vi", since, "to", m.vi, "=", m.vi - since, "video frames, timer", last, "flags", f"{m.u32(0x80207708):08x}", file=log, flush=True)
        last, since = t, m.vi
    if first and m.vi > first + 700 and m.vi - since < 5 and (not stops or m.vi > stops[-1][1] + 600):
        break
for k, t in tasks.items():
    print("oversized task", k, "count", t["n"], "vi", t["vi"], "to", t["vi2"], "first", [hex(q) for q in t["first"][:5]], "last", [hex(q) for q in t["last"][:5]], file=log)
alive = m.vi - since < 40
print("END", "ALIVE" if alive else "STILL STOPPED", "vi", m.vi, "timer", m.u32(T), "still for", m.vi - since, "level", m.s16(LV), "derail vi", first, "total stop", sum(b - a for a, b, _ in stops),
      "flags", f"{m.u32(0x80207708):08x}", "block", m.rdram(0x207700, 0x20).hex(), file=log, flush=True)
