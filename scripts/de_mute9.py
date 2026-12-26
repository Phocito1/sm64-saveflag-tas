"""S-13, RESEARCH ONLY (forced write, L2): one S-11 play that stops in ii8, followed VI by VI. Does the CPU see sAudioEnabled = 0, is the cache line dirty, and which audio task hangs?
Ways: none / RDRAM only (like the RSP) one VI before, in, or after the derail / through the CPU cache (not honest, only shows whether the idea works at all).
    python scripts/de_mute9.py <pic> <index>"""
import ctypes
from de_lib import *
pic, idx = sys.argv[1], int(sys.argv[2]); n64.DLL = ROOT / "external/n64headless_xr/libn64.dll"; m = n64.N64(recompiler=False)
m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2)); m.d.n64_rob_reset()
PB = json.load(open(ROOT / "runs/su/prefix_best.json")); HN = PB["base"] + 53; HEAD = [int(v, 16) for v in (PB["input"] + ["00000000"] * 60)[:HN]]; H = []; seen = set()
for g in sorted((ROOT / "runs/ss").glob("hits.*.jsonl")):
    for l in open(g):
        if l.endswith("\n"):
            j = json.loads(l)
            if j.get("mode") == "ii8" and j["pic"] == pic and "tail" in j and "cpu" in j and tuple(j["tail"]) not in seen: seen.add(tuple(j["tail"])); H.append(j)
e = HEAD + [int(v, 16) for v in H[idx]["tail"]] + [0x00100000] * 3000; m.movie(e); first = H[idx]["first"]
while m.vi < first - 2: m.frame()
st = m.save(); pickle.dump((st, e, first), open(O / f"stop8.{pic}.{idx}.pkl", "wb")); AU = 0x32D57C
for name, at, base in (("none", 0, 0), ("RDRAM", 1, 0xA0000000), ("RDRAM", 2, 0xA0000000), ("RDRAM", 3, 0xA0000000), ("cache", 1, 0x80000000), ("cache", 2, 0x80000000), ("cache", 3, 0x80000000)):
    m.load(st); m.d.n64_rob_reset(); m.movie(e); m.dma_log(True); L = []; last, since = m.u32(T), m.vi; sel = None
    for i in range(1, 300):
        m.frame(); t = m.u32(T)
        if t != last: last, since = t, m.vi
        if i == at: m.w32(base | AU, 0)
        q = m.dma_log(True); odd = sorted(set((x[7], hex(x[1]), x[3] + 8, x[4]) for x in q if x[4] and x[7]))
        if i < 9: L.append((m.vi, "ram", m.rdram(AU, 1)[0], "cpu", m.u8(0x80000000 | AU), "tasks", m.rsp_tasks, "odd", odd[:2], "active", hex(m.u32(0x8032D568)), "pc", hex(m.rsp_reg(32))))
        sel = sel or (m.vi if m.s16(FILE) == 4 else None)
        if m.vi - since > 45 or sel and m.vi > sel + 14: break
    print(name, "write after VI", first - 2 + at, "| select", sel, "| stops" if m.vi - since > 45 else "| alive", "at", m.vi, flush=True)
    for x in L: print("     ", *x, flush=True)
