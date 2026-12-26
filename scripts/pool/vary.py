"""Real-game variants of known input-only triggers: other buttons in the last polls before (and just after) the derail. Real pictures, unmodified ROM, no memory writes.
Tries start from a save state made by replaying the same input from power-on (search only, so hits must be replayed from power-on before they count as L3).
Logs every write of every derailed task, a signature of the outcome, and pool hits.
    python scripts/pool/vary.py <out prefix> <seconds> <seed> [seed ...]      one process per seed"""
import hashlib, json, os, pathlib, random, subprocess, sys, time
R0 = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R0))
POOL = [("debug", 0x32D570, 0x32D588), ("save", 0x2076F0, 0x207718), ("savenum", 0x32DDD8, 0x32DDF0), ("warp", 0x33B248, 0x33B250), ("script", 0x0FA3B0, 0x0FA3C8)]
R = 0x00100000

def worker(prefix, seconds, seed):
    import rsp_vk  # noqa: F401
    from n64 import N64, sym, A, B, Z, CU, CD, CL, CR, DU, DD, DL, DR, L
    from rsp_poweron import entries
    m, rng, f = N64(), random.Random(seed), open(f"{prefix}.{seed}.jsonl", "a")
    src = str(R0.parent / "runs/rsp_vc_all.jsonl")
    surv = [7, 8, 10, 11, 12, 13, 14, 17, 21, 59, 100, 107, 119]          # lines alive in runs/tol/natural.jsonl
    lines = surv + rng.sample([i for i in range(195) if i not in surv], 120); rng.shuffle(lines); lines = [x for x in lines if x in surv][:4] + lines
    if os.environ.get("LINES"): lines = [int(x) for x in os.environ["LINES"].split(",")] * 9   # only these triggers, repeated
    boot = m.save(); T = sym("gGlobalTimer"); t0 = time.time(); n = dict(tries=0, derail=0, distinct=0, inrange=0, hits=0, later=0)
    seen = set()

    def run(st, e, stop, watch=7):
        m.load(st); m.movie(e); m.dma_log(True); first, tasks, v, last, fr = None, {}, 0, -1, 0
        while True:
            m.frame(); v += 1
            log = m.dma_log(True); bad = {x[7] for x in log if x[4]}
            if bad and first is None: first = (m.vi, m.polls)
            for x in log:
                if x[7] in bad or x[7] in tasks:
                    q = tasks.setdefault(x[7], [[], hashlib.md5(), 0]); q[2] += 1; q[1].update(repr(x[:6]).encode())
                    if x[0] and not x[4]: q[0].append((x[1], x[3] + 8))
            t = m.u32(T); fr, last = (fr + 1 if t == last else 0), t
            if first and m.vi > first[0] + watch or not first and m.polls > stop or fr > 5: return first, tasks, fr < 4
    first_boot = True
    for ln in lines:
        if time.time() - t0 > seconds: break
        e, watch = entries(src, ln); e = e + [R] * 400
        if first_boot: first_boot = False
        m.load(boot); m.movie(e); m.recompiler(True, True)
        while m.polls < watch + 59 - 30: m.frame()
        st0 = m.save(); first, tasks, ok = run(st0, e, len(e) - 300)
        if first is None: continue
        d = first[1]; m.load(st0); m.movie(e); S = {}
        for k in (26, 14, 7):
            while m.polls < d - k: m.frame()
            S[k] = m.save()
        fresh, i = [], 0
        while i < 260 and time.time() - t0 < seconds:
            k = rng.choice((26, 14, 14, 7, 7)); v = list(e); i += 1
            for _ in range(rng.randint(1, 5)):
                q = rng.randint(d - k + 1, d + 2); v[q] ^= rng.choice((CU, CD, CL, CR, CU | CD, CL | CR, A, B, Z, L, DU | DL)) << 16
            first, tasks, ok = run(S[k], v, d + 12); n["tries"] += 1
            if first is None: continue
            n["derail"] += 1; sig = "".join(h.hexdigest()[:6] for _, h, _ in tasks.values()); new = sig not in seen; seen.add(sig); fresh.append(new)
            if new:
                n["distinct"] += 1; o = sorted(tasks)
                w = [[a, l, o.index(t)] for t in o for a, l in dict.fromkeys(tasks[t][0]) if 0x8000 <= a < 0x400000 and not 0x1CE000 <= a < 0x207000]
                late = any(x[2] for x in w); n["inrange"] += bool(w); n["later"] += late
                hit = [(p, hex(x[0]), x[1], x[2]) for x in w for p, lo, hi in POOL if lo <= x[0] <= hi]
                f.write(json.dumps(dict(line=ln, d=d, k=k, nt=len(o), ok=ok, w=w[:40], nw=len(w))) + "\n")
                if hit:
                    n["hits"] += 1; print("POOL HIT", hit, "line", ln, "ok", ok, "tasks", len(o), flush=True)
                    f.write(json.dumps(dict(HIT=hit, line=ln, ok=ok, input=[f"{x:08x}" for x in v[:len(e) - 300]])) + "\n")
                f.flush()
            if len(fresh) >= 40 and sum(fresh[-40:]) < 5: break
        print(round(time.time() - t0), "line", ln, "variants", i, n, flush=True)
    f.close(); print("RESULT", n, "seconds", round(time.time() - t0), flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "--worker": worker(sys.argv[2], float(sys.argv[3]), int(sys.argv[4]))
    else:
        ps = [subprocess.Popen([sys.executable, __file__, "--worker", sys.argv[1], sys.argv[2], s], stdout=open(f"{sys.argv[1]}.{s}.log", "a"), stderr=subprocess.STDOUT) for s in sys.argv[3:7]]
        for p in ps: p.wait()
