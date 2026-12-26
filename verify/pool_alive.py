"""Review of N-05: how good is "still running after 7 VIs, tried from a save state" as a price for a real outcome? Unmodified ROM, real pictures, no memory
writes. Search part: button variants as in scripts/pool/vary.py (states of replayed input), watched for 7 and for 120 VIs. Replay part: the same input from
power-on in a fresh process, no state loads: same derailed tasks? alive after 120 VIs?

    python verify/pool_alive.py search <out.jsonl> <seconds> <seed>
    python verify/pool_alive.py replay <in.jsonl> <out.jsonl> <workers> <max inputs>
"""
import hashlib, json, pathlib, random, subprocess, sys, time
ROOT = pathlib.Path("C:/data/N64")
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "search")]
R = 0x00100000


def follow(m, sym, stop, long=120):
    """Run until the first long read, then `long` VIs. Returns a summary or None."""
    m.dma_log(True); first, tasks, fr, last, ok7 = None, {}, 0, -1, None; T = sym("gGlobalTimer")
    while True:
        m.frame(); log = m.dma_log(True); bad = {x[7] for x in log if x[4]}
        if bad and first is None: first = (m.vi, m.polls)
        for x in log:
            if x[7] in bad or x[7] in tasks:
                q = tasks.setdefault(x[7], [[], hashlib.md5()]); q[1].update(repr(x[:6]).encode())
                if x[0] and not x[4]: q[0].append(x[1])
        t = m.u32(T); fr, last = (fr + 1 if t == last else 0), t
        if first and ok7 is None and m.vi > first[0] + 7: ok7 = fr < 4
        if first and fr > 30: ok = False; break
        if first and m.vi > first[0] + long: ok = True; break
        if not first and (m.polls > stop or fr > 30): return None
    k = sorted(tasks); dm = [tasks[t][1].hexdigest()[:8] for t in k]
    w = [sorted({a for a in tasks[t][0] if 0x8000 <= a < 0x400000 and not 0x1CE000 <= a < 0x207000}) for t in k]
    return dict(vi=first[0], poll=first[1], ok7=bool(ok7), ok120=ok, dma=dm, w=w)


mode = sys.argv[1]
if mode == "search":
    import rsp_vk  # noqa: F401
    from n64 import N64, sym, A, B, Z, CU, CD, CL, CR, DU, DL, L
    from rsp_poweron import entries
    out, secs, seed = open(sys.argv[2], "a"), float(sys.argv[3]), int(sys.argv[4])
    m, rng, src = N64(), random.Random(seed), str(ROOT / "runs/rsp_vc_all.jsonl")
    boot = m.save(); t0 = time.time(); lines = [7, 13, 14, 17, 59, 119, 39, 64, 148, 71]; rng.shuffle(lines)
    for ln in lines:
        if time.time() - t0 > secs: break
        e, watch = entries(src, ln); e = e + [R] * 600; m.load(boot); m.movie(e); m.recompiler(True, True)
        while m.polls < watch + 59 - 30: m.frame()
        st = m.save(); r = follow(m, sym, len(e) - 500, 1)
        if r is None: continue
        d = r["poll"]; m.load(st); m.movie(e); S = {}
        for k in (26, 14, 7):
            while m.polls < d - k: m.frame()
            S[k] = m.save()
        for i in range(45):
            if time.time() - t0 > secs: break
            k = rng.choice((26, 14, 14, 7, 7)); v = list(e)
            for _ in range(rng.randint(1, 5)): v[rng.randint(d - k + 1, d + 2)] ^= rng.choice((CU, CD, CL, CR, CU | CD, CL | CR, A, B, Z, L, DU | DL)) << 16
            m.load(S[k]); m.movie(v); r = follow(m, sym, d + 12)
            if r: out.write(json.dumps(dict(r, line=ln, input=[f"{x:08x}" for x in v[:len(e) - 500]])) + "\n"); out.flush()
        print(ln, round(time.time() - t0), flush=True)
elif mode == "one":
    import rsp_vk  # noqa: F401
    from n64 import N64, sym
    r = json.loads(open(sys.argv[2]).read().splitlines()[int(sys.argv[3])]); m = N64(); m.movie([int(x, 16) for x in r["input"]] + [R] * 600)
    while m.polls < r["poll"] - 40: m.frame()
    q = follow(m, sym, r["poll"] + 30)
    print("RESULT" + json.dumps(dict(i=int(sys.argv[3]), line=r["line"], search={k: r[k] for k in ("vi", "ok7", "ok120", "dma", "w")}, real=q)))
else:
    L = [json.loads(x) for x in open(sys.argv[2])]; seen, jobs = set(), []
    for i, r in enumerate(L):
        if tuple(r["dma"]) not in seen: seen.add(tuple(r["dma"])); jobs.append(i)
    jobs = jobs[:int(sys.argv[5])]; run = []; f = open(sys.argv[3], "a")
    while jobs or run:
        while jobs and len(run) < int(sys.argv[4]): run.append(subprocess.Popen([sys.executable, __file__, "one", sys.argv[2], str(jobs.pop(0))], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True))
        o, _ = run.pop(0).communicate()
        for x in o.splitlines():
            if x.startswith("RESULT"): f.write(x[6:] + "\n"); f.flush()
