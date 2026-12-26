"""S-01: a tail from POWER-ON in a fresh process: input only, real pictures, no state, no RAM write, no hook. Long watch.
    python scripts/fast_check.py one <json with "tail"> <log> [cap 5200] [stereo]
    python scripts/fast_check.py watch <seconds> <parallel>      plays every new key hit of runs/fast/*.jsonl (states, L2) -> runs/fast/po/<file>_<line>.json/.txt, resumable
Result line: gap = longest stand-still after the derail, alive = the game moves for 600 video frames after it."""
import glob, hashlib, json, pathlib, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def one(src, log, cap, stereo):
    import rsp_vk  # noqa: F401
    import m64lib
    from n64 import N64, sym
    from pair_verify import entries
    from fast_lib import stars
    e = entries(json.load(open(src))["tail"], "stereo12" if stereo else "headset")
    m, T, LV = N64(), sym("gGlobalTimer"), sym("gCurrLevelNum")
    m.movie(e + [0x00100000] * 9000)
    while m.polls < len(e) - 20:
        m.frame()
    m.dma_log(True)
    first, odd, writes, last, since, gaps, block, fb, hit = None, {}, [], m.u32(T), m.vi, [], m.rdram(0x2076F0, 0x40), b"", None
    while first is None and m.polls < len(e) + (1300 if stereo else 30) or first is not None and m.vi < first + cap:
        if first is None:
            fb = m.rdram(0x3B5000 + 640 * 158, 640 * 38)
        m.frame()
        for x in m.dma_log(True):
            if x[4]:
                q = odd.setdefault(x[7], [hex(x[1]), hex(x[2]), x[3] + 8, x[4], m.vi, 0])
                q[5] += 1
                first = first or m.vi
            if x[0] and x[7] in odd and x[1] < 0x207730 and x[1] + (x[3] + 8) * (x[4] + 1) > 0x207700:
                writes.append([hex(x[1]), x[3] + 8, x[4] + 1, list(odd).index(x[7]), m.vi])
        now = m.rdram(0x2076F0, 0x40)
        if now != block and first:
            block, hit = now, hit or m.vi
        t = m.u32(T)
        if t != last:
            if first and m.vi - since > 5:
                gaps.append((m.vi - since, since))
            last, since = t, m.vi
        if first and m.vi > first + 700 and m.vi - since < 5 and (not gaps or m.vi > sum(gaps[-1]) + 600):
            break
    alive = m.vi - since < 40
    if first and not alive:
        gaps.append((m.vi - since, since))
    fl, st = stars(block[16:])
    r = dict(src=str(src), stereo=stereo, sound=m.u8(sym("gSoundMode")), derail=first, poll=len(e), pic=hashlib.md5(fb).hexdigest()[:8], hit=hit, writes=writes[:4], flags=f"{fl:08x}", stars=st,
             key=bool(fl & 0xA0) and hit is not None, alive=alive, gap=max(gaps)[0] if gaps else 0, gaps=gaps[:6], odd=list(odd.values())[:6], tasks=len(odd), end_vi=m.vi, timer=last, level=m.s16(LV), block=block.hex())
    print("RESULT " + json.dumps(r), file=open(log, "w"), flush=True)


def watch(secs, par):
    D, t0, run = ROOT / "runs/fast/po", time.time(), []
    D.mkdir(exist_ok=True)
    while time.time() - t0 < secs or run:
        run = [p for p in run if p.poll() is None]
        todo, used = [], {}
        for g in sorted(glob.glob(str(ROOT / "runs/fast/farm.[2-9]?.jsonl")) + glob.glob(str(ROOT / "runs/fast/farm.???.jsonl")) + glob.glob(str(ROOT / "runs/fast/steer.*.jsonl"))):
            for i, l in enumerate(open(g)):
                if not l.startswith('{"HIT"') or not l.endswith("\n") or '"key": true' not in l:
                    continue
                c, j = D / f"{pathlib.Path(g).stem}_{i}.json", json.loads(l)
                k = j["pic"], j["flags"], str(j["odd"][1:3])
                if c.exists():
                    used[k] = used.get(k, 0) + 1
                else:
                    todo.append((j["pic"] == "3e0aa760", k, not j["alive"], c, l))
        todo = sorted((used.get(t[1], 0) >= (2 if t[0] else 6), t[0], t[2], used.get(t[1], 0), str(t[3]), t[4]) for t in todo)     # new pictures first, then alive from a state, then sounds not tried
        while todo and len(run) < par and not todo[0][0] and time.time() - t0 < secs:
            c, l = pathlib.Path(todo[0][4]), todo.pop(0)[5]
            c.write_text(l)
            run.append(subprocess.Popen([sys.executable, __file__, "one", str(c), str(c.with_suffix(".txt"))], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        time.sleep(2)


def post(src, par):
    """A checked hit that stands still: the same input with one C button at the poll of the first derail or one of the next two (S-04: that can save the third audio task). From power-on."""
    src = pathlib.Path(src)
    r, j, run = json.loads(src.with_suffix(".txt").read_text()[7:]), json.loads(src.read_text()), []
    p = 2311 + (r["derail"] - 5011) // 2 - 2249
    for k in (0, 1, 2):
        for name, b in (("cd", 4), ("cu", 8), ("cl", 2), ("cr", 1)):
            t = list(j["tail"]) + ["00100000"] * 8
            t[p + k] = f"{int(t[p + k], 16) | b << 16:08x}"
            c = src.with_name(f"{src.stem}_{name}{k}.json")
            c.write_text(json.dumps(dict(j, tail=t, post=[name, k])))
            while len([q for q in run if q.poll() is None]) >= par:
                time.sleep(1)
            run.append(subprocess.Popen([sys.executable, __file__, "one", str(c), str(c.with_suffix(".txt"))], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    for q in run:
        q.wait()


def survey(secs, seed):
    """Random derails of the farm (no hits needed) from power-on, one after the other, equal numbers per kind of plan -> runs/fast/survey/<seed>_<n>.txt"""
    import collections, random
    rng, D, t0, n = random.Random(seed), ROOT / "runs/fast/survey", time.time(), 0
    D.mkdir(exist_ok=True)
    while time.time() - t0 < secs:
        K = collections.defaultdict(list)
        for p in glob.glob(str(ROOT / "runs/fast/pics.*.jsonl")):
            for l in open(p):
                if l.endswith("\n"):
                    q = json.loads(l)
                    K[q["fam"]].append(q)
        if not K:
            time.sleep(5)
            continue
        fam = sorted(K)[n % len(K)]
        c = D / f"{seed}_{n}.json"
        c.write_text(json.dumps(rng.choice(K[fam])))
        subprocess.run([sys.executable, __file__, "one", str(c), str(c.with_suffix(".txt"))], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        n += 1


if __name__ == "__main__":
    if sys.argv[1] == "post":
        post(sys.argv[2], int(sys.argv[3]))
        sys.exit()
    if sys.argv[1] == "survey":
        survey(float(sys.argv[2]), int(sys.argv[3]))
        sys.exit()
    if sys.argv[1] == "one":
        one(sys.argv[2], sys.argv[3], next((int(q) for q in sys.argv[4:] if q.isdigit()), 5200), "stereo" in sys.argv)
    else:
        watch(float(sys.argv[2]), int(sys.argv[3]))
