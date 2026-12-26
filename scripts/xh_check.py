"""S-08: a tail (or a full input list) from POWER-ON in a fresh process: input only, real pictures, no state, no RAM write, no hook. Copy of scripts/xh_check.py for the exit setup; the head file is named in the job.
    python scripts/xh_check.py one <json with "tail" or "input"> <log> [cap 5200]
    python scripts/xh_check.py watch <seconds> <parallel>         plays the key hits of runs/xh/hits.*.jsonl -> runs/xh/po/<file>_<line>.json/.txt, resumable
Result line: gap = longest stand-still after the derail, alive = the game moves at the end."""
import glob, hashlib, json, pathlib, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "search")]
R = 0x00100000


def entries(j):
    if "input" in j:
        return [int(v, 16) for v in j["input"]]
    h = json.load(open(ROOT / j.get("head", "runs/su/prefix_best.json")))["input"]
    return [int(v, 16) for v in h] + [int(v, 16) for v in j["tail"]]


def one(src, log, cap):
    import rsp_vk  # noqa: F401
    from n64 import N64, sym
    from fast_lib import stars
    e = entries(json.load(open(src)))
    m, T, LV = N64(), sym("gGlobalTimer"), sym("gCurrLevelNum")
    m.movie(e + [R] * 9000)
    while m.polls < 2285:
        m.frame()
    m.dma_log(True)
    first, odd, writes, last, since, gaps, block, fb, hit, levels, fpoll = None, {}, [], m.u32(T), m.vi, [], m.rdram(0x2076F0, 0x40), b"", None, [], None
    while first is None and m.polls < len(e) + 30 or first is not None and m.vi < first + cap:
        if first is None:
            fb = m.rdram(0x3B5000 + 640 * 188, 640 * 12)
        m.frame()
        for x in m.dma_log(True):
            if x[4]:
                q = odd.setdefault(x[7], [hex(x[1]), hex(x[2]), x[3] + 8, x[4], m.vi, 0])
                q[5] += 1
                if first is None:
                    first, fpoll = m.vi, m.polls
            if x[0] and x[7] in odd and not 0x1C1000 <= x[1] < 0x201000 and len(writes) < 12:
                writes.append([hex(x[1]), x[3] + 8, x[4] + 1, list(odd).index(x[7]), m.vi])
        now = m.rdram(0x2076F0, 0x40)
        if now != block and first:
            block, hit = now, hit or m.vi
        lv = m.s16(LV)
        if not levels or levels[-1][0] != lv:
            levels.append((lv, m.vi, m.polls))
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
    r = dict(src=str(src), sound=m.u8(sym("gSoundMode")), derail=first, dpoll=fpoll, poll=len(e), pic=hashlib.md5(fb).hexdigest()[:8], hit=hit, writes=writes, flags=f"{fl:08x}", stars=st, key=bool(fl & 0xA0) and hit is not None,
             alive=alive, gap=max(gaps)[0] if gaps else 0, gaps=gaps[:6], odd=list(odd.values())[:6], tasks=len(odd), end_vi=m.vi, timer=last, levels=levels[-6:], block=block.hex())
    print("RESULT " + json.dumps(r), file=open(log, "w"), flush=True)


def spawn(c, cap=5200):
    return subprocess.Popen([sys.executable, __file__, "one", str(c), str(c.with_suffix(".txt")), str(cap)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def watch(secs, par):
    D, t0, run = ROOT / "runs/xh/po", time.time(), []
    while time.time() - t0 < secs or run:
        run, todo, used = [p for p in run if p.poll() is None], [], {}
        for g in sorted(glob.glob(str(ROOT / "runs/xh/hits.*.jsonl")) + glob.glob(str(ROOT / "runs/xh/after.*.jsonl"))):
            for i, l in enumerate(open(g)):
                if not l.endswith("\n"):
                    continue
                c, j = D / f"{pathlib.Path(g).stem}_{i}.json", json.loads(l)
                k = pathlib.Path(g).stem[:5], j["pic"], j["flags"], str(j["odd"][1:3])
                if not j["key"]:
                    continue
                if c.exists():
                    used[k] = used.get(k, 0) + 1
                else:
                    todo.append((k, not j["alive"], c, l))
        todo = sorted((used.get(k, 0), dead, str(c), l) for k, dead, c, l in todo)       # outcomes not tried yet first, alive from a state first
        while todo and len(run) < par and todo[0][0] < 3 and time.time() - t0 < secs:
            c, l = pathlib.Path(todo[0][2]), todo.pop(0)[3]
            c.write_text(l)
            run.append(spawn(c))
        time.sleep(2)


if __name__ == "__main__":
    if sys.argv[1] == "one":
        one(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 5200)
    else:
        watch(float(sys.argv[2]), int(sys.argv[3]))
