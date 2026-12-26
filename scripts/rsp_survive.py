"""RESEARCH ONLY (forced sound position, L2). Real pictures: does the game survive when the far position lasts only F video frames,
and what did the RSP write in the surviving cases?

    python scripts/rsp_survive.py <out.jsonl> <game_frames> <seed> [seed ...]    (one process per seed, at most 6)
"""
import json
import subprocess
import sys

XS, FS, OBSERVE = [-80000.0, -100000.0], [1, 2, 3], 30


def worker(path, frames, seed):
    import rsp_vk  # noqa: F401
    from n64 import sym
    from rsp_natural import Natural
    from rsp_search import analyse
    from rsp_survey_moves import moves
    n = Natural(5, "all", moving=False)
    m, mv = n.m, moves(seed)
    timer, last = sym("gGlobalTimer"), m.polls
    f = open(path, "a")
    for g in range(frames):
        inp = next(mv)
        m.pad(*inp)
        while m.polls == last:
            m.frame()
        last = m.polls
        if g % 3:
            continue
        state = m.save()
        for x in [None] + XS:
            for F in FS if x else [1]:
                m.load(state)
                m.recompiler(cpu=False, rsp=True)
                info = n.hooks(x, frames=F)
                m.pad(*inp)
                m.dma_log(True)
                k0, t0, log = m.rsp_tasks, m.u32(timer), []
                for i in range(OBSERVE):
                    if i == F + 1:
                        m.on_cpu([], None)
                        m.recompiler(cpu=True, rsp=True)
                    m.frame()
                    log += m.dma_log(True)
                r = analyse(log, k0, set())
                f.write(json.dumps(dict(seed=seed, g=g, x=x, F=F, timer=m.u32(timer) - t0, tasks=m.rsp_tasks - k0, notes=len(info["bad"]),
                                        **r)) + "\n")
        f.flush()
        m.on_cpu([], None)
        m.load(state)
        m.recompiler(cpu=True, rsp=True)
    print("RESULT ok")


def stats(prefix):
    import collections
    import glob
    from rsp_lib import symbolize
    rows = [json.loads(v) for p in glob.glob(prefix + ".*") for v in open(p) if v.endswith("}\n")]
    ctl = [r["timer"] for r in rows if r["x"] is None]
    print("controls", len(ctl), "timer+ min", min(ctl), "max", max(ctl), "with odd DMA", sum(r["kind"] != "none" for r in rows if r["x"] is None))
    for x in XS:
        for F in FS:
            rs = [r for r in rows if r["x"] == x and r["F"] == F and r["notes"]]
            ok = [r for r in rs if r["timer"] >= min(ctl) - 3]
            hit = [r for r in ok if r["kind"] != "none"]
            print(f"x {x} F {F}: bad pan reached {len(rs)}, game still running {len(ok)}, of those with odd RSP DMA {len(hit)}")
    c = collections.Counter()
    for r in rows:
        if r["x"] and r["timer"] >= min(ctl) - 3:
            for w in {(w[0], w[1], w[2] + 8, w[3] + 1, w[7]) for w in r["writes"]}:
                c[w] += 1
    print("writes in surviving runs (address, dmem, length, rows, after list-end read)")
    for w, k in c.most_common(30):
        print(f"  {k:4d} {w[0]:06x} {symbolize(w[0]) if w[0] < 0x400000 else 'out of range'} <- {w[1]:04x} len {w[2]:x} rows {w[3]} {w[4]}")


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    elif sys.argv[1] == "--stats":
        stats(sys.argv[2])
    else:
        ps = [(s, subprocess.Popen([sys.executable, __file__, "--worker", f"{sys.argv[1]}.{s}", sys.argv[2], s], stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True)) for s in sys.argv[3:9]]
        for s, p in ps:
            o, e = p.communicate()
            if "RESULT ok" not in o:
                print("seed", s, "failed", e[-400:])
        stats(sys.argv[1])
