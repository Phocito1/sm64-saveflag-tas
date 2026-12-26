"""S-13: the lists of the S-07 fast exit in ii8 (no RAM write; states only to share the common start). Derail VI, list end, writes outside the audio buffers, Castle Grounds VI, alive.
    python scripts/de_rate8.py <seconds> <extra random variants>   -> runs/de/rate8.jsonl"""
import ctypes, glob
from de_lib import *
secs, extra = float(sys.argv[1]), int(sys.argv[2]); n64.DLL = ROOT / "external/n64headless_xr/libn64.dll"; m = n64.N64(recompiler=False)
def load(s): m.load(s); m.d.n64_rob_reset()
m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2)); m.d.n64_rob_reset(); L = {}
for g in sorted(glob.glob(str(ROOT / "runs/s07/rate/*.json"))) + [str(ROOT / "runs/s07/exit_best.json"), str(ROOT / "runs/s07/exit_12.json")]:
    j = json.load(open(g)); L[Path(g).stem if "Path" in globals() else g.replace("\\", "/").split("/")[-1][:-5]] = [int(v, 16) if isinstance(v, str) else v for v in (j["input"] if isinstance(j, dict) else j)]
names = list(L); com = 0
while all(len(L[n]) > com and L[n][com] == L[names[0]][com] for n in names): com += 1
print(len(L), "lists, common polls", com, flush=True); m.movie(L[names[0]])
while m.polls < com - 2: m.frame()
S = m.save(); print("state at", m.vi, m.polls, flush=True); out = open(O / "rate8.jsonl", "a"); T0 = time.time(); rng = random.Random(1330); c = collections.Counter()
def play(name, e):
    load(S); m.movie(e + [0] * 4000); m.dma_log(True); first = None; tasks, wr = {}, []; castle = None; last, since = m.u32(T), m.vi
    while m.vi < 5400 and m.vi - since < 45:
        m.frame()
        for w, dram, sp, l, cnt, skip, pc, task in m.dma_log(True):
            if cnt and task not in tasks: tasks[task] = hex(dram); first = first or m.vi
            if w and task in tasks and not 0x1C1000 <= dram < 0x201000 and len(wr) < 6: wr.append((hex(dram), l + 8, cnt, len(tasks)))
        t = m.u32(T)
        if t != last: last, since = t, m.vi
        if m.s16(LV) != 18 and not castle and m.vi > 4990: castle = (m.vi, m.s16(LV))
    ok = m.vi - since < 45; c[("derail" if first else "no derail") + (" alive" if ok else " stops")] += 1
    out.write(json.dumps(dict(name=name, first=first, ends=list(tasks.values()), writes=wr, castle=castle, alive=ok, vi=m.vi)) + "\n"); out.flush(); print(name, first, list(tasks.values()), wr[:3], castle, "alive" if ok else "stops", m.vi, flush=True)
for n in names:
    if time.time() - T0 < secs: play(n, L[n])
C_ = 0x000F0000 << 0
for i in range(extra):                                                    # other C-button patterns (camera sounds) in the last 40 polls before the jump end
    if time.time() - T0 > secs: break
    n = rng.choice(names); e = list(L[n]); q = min(len(e), 2304) - rng.randrange(8, 40)
    for _ in range(rng.randrange(1, 5)): e[q] ^= rng.choice((0x00010000, 0x00020000, 0x00040000)); q = min(q + rng.randrange(2, 8), 2300)
    play(f"{n}+{i}", e)
print("RESULT", dict(c), flush=True)
