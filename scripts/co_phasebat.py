"""S-14 main battery: the free phase between the sound clock and the picture clock. RESEARCH (own save states, L2; states are exact in the interpreter setting, S-09 section 2).
    python scripts/co_phasebat.py <run.json> <first> <step> [knobs=x4:1,x5:339] [n=32] [set=ii8]      -> runs/co/phase.jsonl
Plays the run from power-on to 10 VI after the sound restarted in the glitch level, saves a state there, then plays on once per phase: the sample clock is held back by k * 16/n samples
(16 samples = one full turn, because the game rounds buffer sizes to 16 samples). Nothing else changes. Memory is never written.
<first> <step>: play phases first, first+step, ... so several processes can share the work. Finished phases are skipped."""
import ctypes, json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import n64  # noqa: E402
ROOT = n64.ROOT
n64.DLL = ROOT / "external/n64headless_co/libn64.dll"
S = n64.sym
LOG = ROOT / "runs/co/phase.jsonl"
run, first, step = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
o = dict(a.split("=", 1) for a in sys.argv[4:])
kn = o.get("knobs", "x4:1,x5:339"); N = int(o.get("n", 32)); mode = o.get("set", "ii8")
name = pathlib.Path(run).stem
sel = "stagesel" in name
e = [int(v, 16) for v in json.load(open(ROOT / run))["input"]]
m = n64.N64(recompiler=False)
K = lambda k, v: m.d.n64_rob_knob(ctypes.c_int(k), ctypes.c_longlong(int(v)))
if mode == "ii8":
    K(3, 2)
for x in filter(None, kn.split(",")):
    K(int(x.split(":")[0][1:]), int(x.split(":")[1]))
m.movie(e + ([0] * 3000 if len(e) > 3000 else [0x00100000] * 6000))
def ab():
    n = m.d.n64_rob_count(); b = (ctypes.c_uint32 * (6 * max(n, 1)))(); m.d.n64_rob_get(b); m.d.n64_rob_log(1)
    return [b[i * 6 + 4] // 4 for i in range(n) if b[i * 6] == 4]
while m.s16(S("gCurrLevelNum")) != 18 or m.vi < 3000:      # Vanish Cap level
    m.frame()
lv = m.vi
while m.vi < lv + 25:
    m.frame()
st = m.save(); print(name, "level at VI", lv, "state at", m.vi, flush=True)
done = {(r["run"], r["knobs"], r["k"], r["n"], r["mode"]) for r in map(json.loads, LOG.read_text().splitlines())} if LOG.exists() else set()
for k in range(first, N, step):
    if (name, kn, k, N, mode) in done:
        continue
    t0 = time.time(); m.load(st); m.d.n64_rob_reset(); m.d.n64_rob_log(1); K(17, round(k * 16 / N * 5858.193))
    f = byte = None; lens = []; tasks = []; wr = []; last = -1; since = 0; lvls = []; log = False
    end = 5400 if sel else 5250
    while m.vi < end:
        if not log and m.polls >= 2200:
            m.dma_log(True); log = True
        m.frame(); lens += ab()
        if log:
            for w, dram, sp, ln, cnt, skip, pc, task in m.dma_log(True):
                if cnt == 255 and not w and f is None:
                    f = dict(vi=m.vi, poll=m.polls, e=hex(dram))
                    nlen = len(lens)
                if cnt and (not tasks or tasks[-1][0] != task) and len(tasks) < 8:
                    tasks.append([task, m.vi, hex(dram), cnt])
                if w and f and not 0x1C1000 <= dram < 0x201000 and not 0x227000 <= dram < 0x247000 and len(wr) < 12:
                    wr.append([m.vi, hex(dram), ln + 8, cnt + 1, skip])
        t = m.u32(S("gGlobalTimer"))
        if t != last:
            last, since = t, m.vi
        if byte is None and m.rdram(0x32D58C, 4)[0]:
            byte = m.vi
        L = m.s16(S("gCurrLevelNum"))
        if not lvls or lvls[-1][0] != L:
            lvls.append([L, m.vi])
        if f and m.vi - since > 120 or m.vi > 5120 and f is None:
            break
    fl = m.u32(0x80207708)
    r = dict(run=name, knobs=kn, mode=mode, k=k, n=N, glitch=f, land=(byte is not None) if sel else bool(f) and bool(fl & 0xA0), flags=f"{fl:08x}", byte=byte, alive=m.vi - since < 40, reached=any(x[0] == 25 for x in lvls) if sel else None,
             tasks=tasks, writes=wr, levels=lvls, last_sizes=lens[:nlen][-12:] if f else None, total=sum(lens[:nlen]) if f else None, lens=lens[:nlen][-400:] if f else None, sec=round(time.time() - t0))
    with LOG.open("a") as h:
        h.write(json.dumps(r) + "\n")
    print(k, f, "write", r["land"], r["flags"], "alive", r["alive"], "reached", r["reached"], r["last_sizes"], r["sec"], "s", flush=True)
