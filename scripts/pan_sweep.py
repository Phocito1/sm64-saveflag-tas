"""RESEARCH ONLY (forced state, L2). Sweep the forced pan value and start frame; report RSP writes that a
control run (pan 0.5, same start state) never makes.

    python scripts/pan_sweep.py <movie.json> <out.json> [first_wait last_wait]
One process per start frame. Every pan value starts from the same save state inside that process.
"""
import json
import struct
import subprocess
import sys

PANS = [-(i + 0.5) / 10 for i in range(1, 129, 2)]
VIS = 16


def worker(movie, wait):
    from n64 import N64, sym
    from tas import Tas
    m = N64()
    entries = Tas.load_movie(movie)
    m.movie(entries)
    while m.polls < len(entries):
        m.frame(10)
    m.frame(wait)
    state = m.save()

    def run(pan):
        m.load(state)
        m.recompiler(cpu=False, rsp=True)
        bits = struct.unpack(">I", struct.pack(">f", pan))[0]
        hits = [0]

        def hook(pc):
            if hits[0] < 4:
                hits[0] += 1
                m.set_reg(6, bits)

        m.on_cpu([sym("note_set_vel_pan_reverb")], hook)
        m.dma_log(True)
        timer, tasks = m.u32(sym("gGlobalTimer")), m.rsp_tasks
        log = []
        for _ in range(VIS):
            m.frame()
            log += m.dma_log(True)
        return dict(timer=m.u32(sym("gGlobalTimer")) - timer, tasks=m.rsp_tasks - tasks, pc=m.rsp_reg(32),
                    halted=m.rsp_reg(33), hits=hits[0]), log, tasks

    def pages(log):
        out = set()
        for w, dram, sp, length, count, skip, pc, task in log:
            if w:
                for row in range(count + 1):
                    a = dram + row * (length + 8 + skip)
                    out.update(range(a >> 8, (a + length >> 8) + 1))
        return out

    base_info, base_log, _ = run(0.5)
    base_pages = pages(base_log)
    rows = [dict(pan=0.5, wait=wait, **base_info, control=True, new=[], new_count=0, long_reads=sum(1 for e in base_log if e[4]))]
    for pan in PANS:
        info, log, t0 = run(pan)
        new = [(e[1], e[2], e[3], e[4], e[5], e[6], e[7] - t0) for e in log if e[0] and pages([e]) - base_pages]
        rows.append(dict(pan=pan, wait=wait, **info, new=new[:60], new_count=len(new),
                         long_reads=sum(1 for e in log if e[4])))
    print("RESULT" + json.dumps(rows))


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], int(sys.argv[3]))
        sys.exit()
    movie, out = sys.argv[1:3]
    first, last = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (30, 41)
    procs = [(w, subprocess.Popen([sys.executable, __file__, "--worker", movie, str(w)], stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True)) for w in range(first, last + 1)]
    rows = []
    for w, p in procs:
        o, e = p.communicate(timeout=300)
        line = [x for x in o.splitlines() if x.startswith("RESULT")]
        if line:
            rows += json.loads(line[0][6:])
        else:
            print("wait", w, "FAILED", p.returncode, e[-300:])
    json.dump(rows, open(out, "w"))
    groups = {}
    for r in rows:
        key = (r["wait"], r["timer"], r["tasks"], r["halted"], r["pc"] if r["halted"] else -1, r["long_reads"],
               r["new_count"], tuple(tuple(x[:3]) for x in r["new"][:5]))
        groups.setdefault(key, []).append(r["pan"])
    for k, pans in sorted(groups.items(), key=lambda kv: (kv[0][0], -len(kv[1]))):
        print(f"wait {k[0]} n={len(pans):2d} pan {pans[0]:6.2f} timer+{k[1]} tasks {k[2]} halted {k[3]} long {k[5]} new {k[6]} "
              + " ".join(f"{a:06x}<{s:03x}+{l:x}" for a, s, l in k[7]))
