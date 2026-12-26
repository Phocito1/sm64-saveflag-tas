"""Read-only replay from power-on in the real-picture build (no memory writes, no state loads) of one entry of
runs/mov_vc_trigger_list.json. Follows the game for many VIs and captures every audio task with an oversized command.

    python scripts/smp_vk_follow.py <entry> <VIs after trigger> <out.pkl or -> [stereo]
"""
import json
import pickle
import zlib
import rsp_vk  # noqa: F401
from smp_lib import *
sys.path.insert(0, str(ROOT / "search"))
import m64lib
from n64 import N64, sym

R = 0x00100000
i, vis, out, stereo = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], len(sys.argv) > 4
t = json.loads((ROOT / "runs/mov_vc_trigger_list.json").read_text())["triggers"][i]
e = m64lib.headset()[:2249] + [int(v, 16) for v in t["tail"]]
if stereo:   # the menu edit of verify/skeptic_menu_edit.py: only polls 151 to 181 differ
    n = int(sys.argv[4])
    for p in range(151, 170):
        k = p - 151
        e[p] = (0x80000000 if k >= n and p % 2 == 0 else 0) | (0x88 if k < n else 0) << 8 | (0x78 if k < 3 else 0)
    for p in range(170, 182):
        k = p - 170
        e[p] = (0x88 if k < 12 - n else 0) << 8 | (0x78 if k < 3 else 0)

m = N64()
m.movie(e + [R] * 3000)
while m.vi < t["first_bad"][1] - 4:
    m.frame()
print("entry", i, "vi", m.vi, "first_bad", t["first_bad"], "stereo", stereo, "sound mode", m.u8(sym("gSoundMode")), flush=True)
m.dma_log(True)
P = sym("gMarioStates")
last, caps = None, []


def over(c):
    a, n = c["list"]
    r = []
    for k in range(a, a + n, 8):
        w0, w1 = struct.unpack_from(">II", c["ram"], k)
        if w1 & 0xFFFF > 0x600 and ((w0 >> 24 == 8 and not w0 >> 16 & 8) or w0 >> 24 in (2, 10)):
            r.append(((k - a) // 8, w0, w1))
    return r


def state(tag):
    s = (m.u32(sym("gGlobalTimer")), m.s16(sym("gCurrLevelNum")), hex(m.u32(P + 0xC)), [round(m.f32(P + 0x3C + 4 * k)) for k in range(3)])
    print(tag, "vi", m.vi, "polls", m.polls - 59, "tasks", m.rsp_tasks, "timer", s[0], "level", s[1], "action", s[2], "pos", s[3], flush=True)
    return s[0]


for _ in range(24):
    n = m.rsp_tasks
    cs = capture(m, 1, sym)
    log = m.dma_log(True)
    for c in cs:
        o = over(c)
        d = [x for x in log if x[7] == c["task"] + 1 and x[6] < 0x1000]
        lg = [x for x in d if x[4]]
        if o or lg:
            first = next((k for k, x in enumerate(d) if x[4]), len(d))
            print("  task", c["task"] + 1, "cmds", c["list"][1] // 8, "oversized", len(o), "first", o[0][0] if o else None,
                  f"{o[0][1]:08x} {o[0][2]:08x}" if o else "", "DMAs", len(d), "long", len(lg), "from the first long on:",
                  [("W" if x[0] else "R", hex(x[1]), hex(x[2]), hex(x[3]), x[4], hex(x[6])) for x in d[first:first + 8]], flush=True)
            caps.append(dict(c, ram=zlib.compress(c["ram"], 1), dma=d, over=o))
    state("")
m.recompiler(cpu=True, rsp=True)
m.on_cpu([], None)
for _ in range(max(0, vis // 30)):
    m.frame(30)
    state("later")
if out != "-":
    pickle.dump(caps, open(out, "wb"))
