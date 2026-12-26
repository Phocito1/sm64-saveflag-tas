"""Read-only. Replay every known input-only trigger from power-on with real pictures and log ALL RSP writes of the derailed tasks, with data.
Unlike scripts/rsp_poweron.py this keeps writes inside 0x1C1000-0x246000 (audio heap, stacks, gSaveBuffer) when the page was never written by
the RSP in the 300 VIs before the first derailed task, and it stores the first 32 bytes that landed. No hooks, no state loads, no memory writes.

    python scripts/tol_natural.py <out.jsonl> <workers> <source.jsonl|movie.json> [...]        resumable: jobs already in out are skipped
"""
import json
import pathlib
import subprocess
import sys

SHIFT, R = 59, 0x00100000


def worker(src, line):
    import rsp_vk  # noqa: F401
    from n64 import N64, sym
    from rsp_poweron import entries
    e, watch = entries(src, line)
    m = N64()
    m.movie(e + [R] * 3000)
    while m.polls < watch + SHIFT - 100:
        m.frame()
    m.dma_log(True)
    T, LV = sym("gGlobalTimer"), sym("gCurrLevelNum")
    pages, recs, first, frozen, last, bad, v = set(), [], None, 0, -1, set(), 0
    counts = {}
    while True:
        m.frame()
        v += 1
        log = m.dma_log(True)
        for w, dram, sp, ln, cnt, skip, pc, task in log:
            if cnt or (not w and sp & 0x1000 and not 0x32B260 <= dram < 0x32D700):
                bad.add(task)
                first = first or v
        ram = m.rdram() if any(w and first for w, *_ in log) else b""
        for w, dram, sp, ln, cnt, skip, pc, task in log:
            if not w:
                continue
            a, n = dram & 0xFFFFFF, (ln & 0xFFF) + 8
            if first is None:
                pages.update(range(a >> 8, (a + n + 255) >> 8))
                continue
            new = any(p not in pages for p in range(a >> 8, (a + n - 1 >> 8) + 1))
            if task in bad or new:
                k = (a, n, cnt, new)
                counts[k] = counts.get(k, 0) + 1
                if counts[k] == 1 and len(recs) < 400:
                    recs.append([m.vi, task, a, sp, n, cnt + 1, skip, pc, int(task in bad), int(new), ram[a:a + min(n, 32)].hex() if a < 0x400000 else ""])
        t = m.u32(T)
        frozen, last = (frozen + 1 if t == last else 0), t
        if frozen > 30 or first is not None and v > first + 150 or first is None and v > 700:
            break
    print("RESULT" + json.dumps(dict(src=pathlib.Path(src).name, line=line, first=first, vi=m.vi, alive=first is not None and frozen < 5, level=m.s16(LV),
                                     bad=len(bad), pages=len(pages), recs=recs, times=sum(counts.values()))))


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], int(sys.argv[3]))
        sys.exit()
    out, n = pathlib.Path(sys.argv[1]), int(sys.argv[2])
    done = {(r["src"], r["line"]) for r in map(json.loads, out.read_text().splitlines())} if out.exists() else set()
    jobs = [(s, i) for s in sys.argv[3:] for i in (range(len(open(s).read().splitlines())) if s.endswith(".jsonl") else [0])
            if (pathlib.Path(s).name, i) not in done]
    running = []
    with open(out, "a") as f:
        while jobs or running:
            while jobs and len(running) < n:
                s, i = jobs.pop(0)
                running.append((s, i, subprocess.Popen([sys.executable, __file__, "--worker", s, str(i)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)))
            s, i, p = running.pop(0)
            o, e = p.communicate()
            r = [q for q in o.splitlines() if q.startswith("RESULT")]
            if r:
                f.write(r[0][6:] + "\n")
                f.flush()
            else:
                print(s, i, "failed", e[-300:], flush=True)
