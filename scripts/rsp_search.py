"""RESEARCH ONLY (forced sound position, L2). Random seeded play with real pictures; at every game frame, branch, force the far
sound position for a few VIs on the full core, and record what the RSP does.

    python scripts/rsp_search.py <out.jsonl> <game_frames> <seed> [seed ...]    (one process per seed, at most 6; appends)
    Seeds of 100 and up leave sounds within 4000 units of the camera alone (mode "other" of rsp_natural.py).
Only the sound position is forced. Pictures, sounds and command lists come from the seeded controller input.
"""
import json
import subprocess
import sys

XS = [-80000.0, -150000.0]
VIS = 4


def analyse(log, tasks0, seen):
    """Split the DMA log of a forced branch into the facts we need."""
    out = dict(kind="none", end=None, first=None, writes=[], imem=[], long=0)
    after = False
    for e in log:
        w, dram, sp, ln, cnt, skip, pc, task = e
        if not w and cnt == 255 and sp == 0x380 and out["end"] is None and 0x1CE000 <= dram < 0x1D8000:
            out["end"], after = dram, True
        if cnt:
            out["long"] += 1
        new = bool(w) and not 0x1C1000 <= dram < 0x246000  # outside the audio, graphics task and pool buffers
        imem = not w and sp & 0x1000 and not 0x32B260 <= dram < 0x32D700  # not a microcode load
        if (new or imem) and out["first"] is None:
            out["first"] = ("W" if w else "I", dram, sp, ln, cnt, pc, task - tasks0)
        if new and len(out["writes"]) < 24:
            out["writes"].append((dram, sp, ln, cnt, skip, pc, task - tasks0, after))
        if imem and len(out["imem"]) < 8:
            out["imem"].append((dram, sp, ln, cnt, skip, pc, task - tasks0, after))
    f = out["first"]
    if f:
        out["kind"] = ("silent" if f[0] == "W" and f[1] == 0 and out["end"] else
                       "imem" if f[0] == "I" else "write<4M" if f[1] < 0x400000 else "write>4M")
    elif out["long"]:
        out["kind"] = "long only"
    return out


def worker(path, frames, seed):
    import rsp_vk  # noqa: F401
    from rsp_natural import Natural, pages
    from rsp_survey_moves import moves
    from n64 import sym
    n = Natural(5, "other" if seed >= 100 else "all", moving=False)
    m = n.m
    mv, seen, last = moves(seed), set(), m.polls
    m.dma_log(True)
    f = open(path, "a")
    for g in range(frames):
        inp = next(mv)
        m.pad(*inp)
        while m.polls == last:
            m.frame()
        last = m.polls
        for e in m.dma_log(True):
            if e[0]:
                seen |= pages(e)
        state = m.save()
        ctl = None
        for x in XS:
            m.load(state)
            m.recompiler(cpu=False, rsp=True)
            info = n.hooks(x, frames=VIS)
            m.pad(*inp)
            m.dma_log(True)
            k0, t0, log = m.rsp_tasks, m.u32(sym("gGlobalTimer")), []
            for i in range(VIS):
                m.frame()
                log += m.dma_log(True)
            r = analyse(log, k0, seen)
            if info["bad"]:
                f.write(json.dumps(dict(seed=seed, g=g, x=x, timer=m.u32(sym("gGlobalTimer")) - t0, tasks=m.rsp_tasks - k0,
                                        notes=len({b[1] for b in info["bad"]}), vel=max(b[3] for b in info["bad"]), **r)) + "\n")
        f.flush()
        m.on_cpu([], None)
        m.load(state)
        m.recompiler(cpu=True, rsp=True)
        m.dma_log(True)
    print("RESULT ok", seed)


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    else:
        out, frames, seeds = sys.argv[1], sys.argv[2], sys.argv[3:]
        ps = [(s, subprocess.Popen([sys.executable, __file__, "--worker", f"{out}.{s}", frames, s], stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True)) for s in seeds[:6]]
        for s, p in ps:
            o, e = p.communicate()
            if "RESULT ok" not in o:
                print("seed", s, "failed", e[-300:])
