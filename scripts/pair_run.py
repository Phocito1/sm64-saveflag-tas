"""N-06: play input lists from POWER-ON (fresh process each, real pictures, no state loads, no RAM writes, no hooks) and record the first derail.

    python scripts/pair_run.py <jobs.jsonl> <out dir> <workers> [watch VIs]
A job line: {"name": .., "tail": [hex polls after head index 2249], "stop": last useful poll}. After the tail R stays held.
Out: <out dir>/<name>.pkl with, for the video frame in which the first odd DMA (count != 0) of an audio task happens, what was there at the
start of that frame: RDRAM, audio list through the CPU cache, DMEM, IMEM, and the DMA list ares made then. Resumable: existing files are skipped.
"""
import json
import pathlib
import pickle
import subprocess
import sys
import time
import zlib

HEAD = 2249
R = 0x00100000


def worker(name, jobfile, out, watch):
    import rsp_vk  # noqa: F401  real pictures
    import m64lib
    from n64 import N64, sym
    job = next(j for j in map(json.loads, open(jobfile)) if j["name"] == name)
    e = m64lib.headset()[:HEAD] + [int(v, 16) for v in job["tail"]]
    t0 = time.time()
    m = N64()
    m.movie(e + [R] * 3000)
    stop = len(e) + 14
    start = job.get("start", len(e) - 16)
    while m.polls < start:
        m.frame()
    m.dma_log(True)
    T, SV = sym("gGlobalTimer"), 0x207690
    audio = {k: m.u32(sym(k)) for k in ("gAudioTask",)}
    first, later, bad, last, frozen, v, polls0 = None, [], set(), -1, 0, 0, 0
    save0 = m.rdram(SV, 0x90)
    while True:
        if first is None:
            pre = dict(ram=m.rdram(), dmem=m.rsp_mem(), task=m.u32(sym("gAudioTask")), polls=m.polls, vi=m.vi, tasks=m.rsp_tasks)
            pre["ost"] = m.read(pre["task"], 0x50)
        m.frame()
        v += 1
        log = m.dma_log(True)
        new = {x[7] for x in log if x[4]}
        if new and first is None:
            first = v
            k = min(new)
            pre["k"], pre["dma"] = k, [x for x in log if x[7] == k][:4000]
            pre["ram"] = zlib.compress(pre["ram"], 1)
            pre["flags_before"] = save0
        bad |= new
        if first is not None:
            for x in log:
                if x[7] in bad and x[0] and len(later) < 4000:
                    later.append((x[1], x[3] + 8, x[4], x[7] - pre["k"], m.vi))
        t = m.u32(T)
        frozen, last = (frozen + 1 if t == last else 0), t
        if first is None and m.polls > stop or first is not None and v > first + watch or frozen > 30:
            break
    r = dict(name=name, derail=first is not None, later=later, frozen=frozen, end_vi=m.vi, seconds=round(time.time() - t0, 1),
             save=m.rdram(SV, 0x90), save0=save0)
    if first is not None:
        r["pre"] = pre
    p = pathlib.Path(out) / f"{name}.pkl"
    p.with_suffix(".tmp").write_bytes(pickle.dumps(r))
    p.with_suffix(".tmp").replace(p)
    print("RESULT", name, "derail" if r["derail"] else "none", "vi", m.vi, "frozen", frozen, "s", r["seconds"], flush=True)


def pool(jobs, out, workers, watch=8):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    todo = [j["name"] for j in map(json.loads, open(jobs)) if not (out / f"{j['name']}.pkl").exists()]
    run, t0, n = [], time.time(), 0
    log = open(out / "run.log", "a")
    while todo or run:
        while todo and len(run) < workers:
            k = todo.pop(0)
            run.append((k, subprocess.Popen([sys.executable, __file__, "--worker", k, str(jobs), str(out), str(watch)], stdout=subprocess.PIPE,
                                            stderr=subprocess.STDOUT, text=True), time.time()))
        time.sleep(.1)
        for q in list(run):
            if q[1].poll() is not None or time.time() - q[2] > 240:
                if q[1].poll() is None:
                    q[1].kill()
                run.remove(q)
                n += 1
                o = [s for s in q[1].stdout.read().splitlines()]
                s = next((s for s in o if s.startswith("RESULT")), f"FAILED {q[0]} " + " | ".join(o[-3:]))
                print(round(time.time() - t0), n, len(todo), s, file=log, flush=True)
    print("done", n, "runs", round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]))
    else:
        pool(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 8)
