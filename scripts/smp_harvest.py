"""Collect the audio tasks that contain a bad pan, for all known input-only triggers, and run them in the offline RSP.

    python scripts/smp_harvest.py <out.pkl> [moat]
VCUtM triggers of runs/mov_vc_trigger_list.json start from a state at movie poll 2190 (search convenience: the same tails replay
from power-on, see search/mov_verify.py). moat: runs/trigger_natural.json from power-on.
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

out = sys.argv[1]
N = {1: "ADPCM", 2: "CLEAR", 3: "ENV", 4: "LOAD", 5: "RESAMPLE", 6: "SAVE", 7: "SEGMENT", 8: "SETBUFF", 9: "SETVOL", 10: "MOVE", 11: "BOOK", 12: "MIX", 13: "INTER", 15: "LOOP"}


def bad(c):
    a, n = c["list"]
    for i in range(a, a + n, 8):
        w0, w1 = struct.unpack_from(">II", c["ram"], i)
        if w0 >> 24 in (8, 10, 2) and w1 & 0xFFFF > 0x600:
            return i
    return None


runs = []
m = N64()
if len(sys.argv) > 2:
    runs.append(("moat", None))
else:
    state, _ = pickle.loads((ROOT / "runs/mov_cache/vc_2190.pkl").read_bytes())
    j = json.loads((ROOT / "runs/mov_vc_trigger_list.json").read_text())
    key = [k for k, v in j.items() if isinstance(v, list)][0]
    print({k: (v if k != key else len(v)) for k, v in j.items()}, list(j[key][0]))
    runs += [(i, t) for i, t in enumerate(j[key])]
s, res = Sim(), []
for name, t in runs:
    if t is None:
        e = Tas.load_movie(ROOT / "runs/trigger_natural.json")
        m.movie(e + [0x00100000] * 400)
        while m.polls < 2420 + 59:
            m.frame()
        vis = 14
    else:
        m.load(state)
        m.recompiler(cpu=True, rsp=True)
        m.on_cpu([], None)
        e = m64lib.headset()[:2190 + 59] + [int(v, 16) for v in t["tail"]]
        m.movie(e + [0x00100000] * 400)
        while m.vi < t["first_bad"][1] - 6:
            m.frame()
        vis = 16
    m.dma_log(True)
    caps = capture(m, vis, sym)
    dma = m.dma_log(True)
    for c in caps:
        b = bad(c)
        if b is None:
            continue
        s.load(c["ram"], c["dmem"], c["imem"])
        s.run(0, 30000000)
        real = [d for d in dma if d[7] == c["task"] + 1 and d[6] < 0x1000]
        mine = [(d[0], d[1], d[2], d[3], d[4], d[5]) for d in s.log]
        n = next((i for i, (x, y) in enumerate(zip(real, mine)) if x[:6] != y), min(len(real), len(mine)))
        w = struct.unpack_from(">II", c["ram"], b)
        print(f"run {name} pans {t and t['pans']} vi {c['vi']} bad at {(b - c['list'][0]) // 8}/{c['list'][1] // 8} {w[0]:08x} {w[1]:08x} ares {len(real)} sim {len(mine)} same {n} stop {s.why} {s.pc:03x} instr {s.instr}", flush=True)
        c.update(run=name, bad=b, match=n == len(real) == len(mine), pans=t and t["pans"])
        c["ram"] = zlib.compress(c["ram"], 1)
        res.append(c)
pickle.dump(res, open(out, "wb"))
print("kept", len(res))
