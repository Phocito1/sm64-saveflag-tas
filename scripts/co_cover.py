"""S-14: which stored save-flag inputs work in which sound phase? RESEARCH (own save states, L2, interpreter setting; memory is never written).
    python scripts/co_cover.py <process number> <processes> [n=32] [knobs=x4:1,x5:339] [pat=60?,43?,12?] [out=cover.jsonl]
All inputs share the first 2243 polls. For each phase k the common part is played once from the level start with the sample clock held back by k*16/n samples, then every input is played from there."""
import ctypes, glob, hashlib, json, os, sys, time
import n64
ROOT = n64.ROOT
n64.DLL = ROOT / "external/n64headless_co/libn64.dll"
S = n64.sym
me, procs = int(sys.argv[1]), int(sys.argv[2])
o = dict(a.split("=", 1) for a in sys.argv[3:])
N, kn = int(o.get("n", 32)), o.get("knobs", "x4:1,x5:339")
LOG = ROOT / "runs/co" / o.get("out", "cover.jsonl")
HEAD = 2243
rf4 = [int(v, 16) for v in json.load(open(ROOT / "runs/library/saveflag_rf4.json"))["input"]]
H0 = rf4[:HEAD]
IN, had = [("rf4", rf4[:2330], "4a17278e")], set()
for g in o.get("pat", "60?,43?,12?").split(","):
    for f in sorted(glob.glob(str(ROOT / f"runs/rf/hits.{g}.jsonl"))):
        for i, l in enumerate(open(f)):
            h = json.loads(l); t = [int(v, 16) if isinstance(v, str) else v for v in h["tail"]]
            if h["head"] == "2.6" and h["alive"] and int(h["flags"], 16) & 0xA0 and str(t) not in had:
                had.add(str(t)); IN.append((f"h{os.path.basename(f).split('.')[1]}_{i}", H0 + t, h["flags"]))
print(len(IN), "inputs", flush=True)
m = n64.N64(recompiler=False)
K = lambda k, v: m.d.n64_rob_knob(ctypes.c_int(k), ctypes.c_longlong(int(v)))
K(3, 2)
for x in filter(None, kn.split(",")):
    K(int(x.split(":")[0][1:]), int(x.split(":")[1]))
R = 0x00100000
m.movie(H0 + [R] * 300)
while m.s16(S("gCurrLevelNum")) != 18 or m.vi < 3000:
    m.frame()
for _ in range(25):
    m.frame()
st = m.save(); print("level state at VI", m.vi, flush=True)
done = {(r["name"], r["k"], r["n"], r["knobs"]) for r in map(json.loads, LOG.read_text().splitlines())} if LOG.exists() else set()
for k in [x for x in range(N) if x % procs == me]:
    todo = [x for x in IN if (x[0], k, N, kn) not in done]
    if not todo:
        continue
    m.load(st); m.d.n64_rob_reset(); K(17, round(k * 16 / N * 5858.193))
    m.movie(H0 + [R] * 300)
    while m.polls < HEAD - 1:
        m.frame()
    sk = m.save()
    for name, e, want in todo:
        t0 = time.time(); m.load(sk); m.d.n64_rob_reset(); m.movie(e + [R] * 600); m.dma_log(True)
        f = None; wr = []; last = -1; since = 0; task = []
        pre = m.rdram(0x207700, 0x30)
        while m.vi < 5140 and (f is None or m.vi < f[0] + 90):
            m.frame()
            for w, dram, sp, ln, cnt, skip, pc, tk in m.dma_log(True):
                if cnt and not w:
                    if cnt == 255 and f is None: f = (m.vi, m.polls, hex(dram))
                    if len(task) < 5 and (not task or task[-1][0] != tk): task.append((tk, hex(dram), cnt))
                if w and f and not 0x1C1000 <= dram < 0x201000 and not 0x227000 <= dram < 0x247000 and len(wr) < 6: wr.append([hex(dram), ln + 8, cnt + 1])
            t = m.u32(S("gGlobalTimer"))
            if t != last: last, since = t, m.vi
            if f and m.vi - since > 40: break
        fl = m.u32(0x80207708); alive = m.vi - since < 12
        r = dict(name=name, k=k, n=N, knobs=kn, derail=f, flags=f"{fl:08x}", want=want, usable=bool(f and fl & 0xA0 and alive), route=bool(f and alive and fl & 0xA0 and f"{fl:08x}" == want), alive=alive, tasks=task, writes=wr, sec=round(time.time() - t0, 1))
        with LOG.open("a") as h: h.write(json.dumps(r) + "\n")
    print(k, "done", time.strftime("%H:%M"), flush=True)
