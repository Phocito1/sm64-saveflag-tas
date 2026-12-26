"""Collect every audio task that holds an oversized command, for all known input-only triggers (plain build, no memory writes).

    python scripts/smp_grab.py <out.pkl> <worker> <workers>
VCUtM entries start from a state at movie poll 2190 (convenience: the same tails replay from power-on, search/mov_verify.py). Worker 0
also does the moat movie from power-on. Prints the class of each oversized command and what the offline RSP does with the task.
"""
import json
import pickle
import sys
import zlib
from smp_lib import *
sys.path.insert(0, str(ROOT / "search"))
import m64lib
from n64 import N64, sym
from tas import Tas

out, w, nw = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])


def cmds(c):
    a, n = c["list"]
    return [struct.unpack_from(">II", c["ram"], i) for i in range(a, a + n, 8)]


def oversized(l):
    r = []
    for i, (a, b) in enumerate(l):
        op, n = a >> 24, b & 0xFFFF
        if n > 0x600 and ((op == 8 and not a >> 16 & 8) or op in (2, 10)):
            r.append(i)
    return r


m, s, res = N64(), Sim(), []
state, _ = pickle.loads((ROOT / "runs/mov_cache/vc_2190.pkl").read_bytes())
trig = json.loads((ROOT / "runs/mov_vc_trigger_list.json").read_text())["triggers"]
jobs = ([None] if w == 0 else []) + [i for i in range(len(trig)) if i % nw == w]
for j in jobs:
    if j is None:
        e = Tas.load_movie(ROOT / "runs/trigger_natural.json")
        m.movie(e + [0x00100000] * 400)
        while m.polls < 2422 + 59:
            m.frame()
        vis, name = 12, "moat"
    else:
        t = trig[j]
        m.load(state)
        m.recompiler(cpu=True, rsp=True)
        m.on_cpu([], None)
        m.movie(m64lib.headset()[:2249] + [int(v, 16) for v in t["tail"]] + [0x00100000] * 400)
        while m.vi < t["first_bad"][1] - 3:
            m.frame()
        vis, name = 14, f"vc{j:02d}"
    for c in capture(m, vis, sym):
        l = cmds(c)
        o = oversized(l)
        if not o:
            continue
        i = o[0]
        op, (w0, w1) = l[i][0] >> 24, l[i]
        kind = {2: "clear", 8: "setbuff", 10: "move"}[op]
        s.load(c["ram"], c["dmem"], c["imem"])
        s.d.smp_run
        s.run(0, 3000000)
        k = [d for d in s.log if d[4] or d[0]]
        first = next((n for n, d in enumerate(s.log) if d[4]), None)
        print(name, "pans", j is not None and trig[j]["pans"], "vi", c["vi"], "n", len(l), "oversized", len(o), "first", i, kind, f"{w0:08x} {w1:08x}",
              "next", [f"{a:08x} {b:08x}" for a, b in l[i + 1:i + 3]], "sim", s.why, f"{s.pc:03x}",
              "after", [(("W" if d[0] else "R"), hex(d[1]), hex(d[2]), hex(d[3]), d[4]) for d in s.log[max(first - 1, 0):first + 3]] if first is not None else None, flush=True)
        c.update(name=name, over=o, idx=i, vi0=c["vi"])
        c["ram"] = zlib.compress(c["ram"], 1)
        res.append(c)
pickle.dump(res, open(out, "wb"))
print("kept", len(res))
