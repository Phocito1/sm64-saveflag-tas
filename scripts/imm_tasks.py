"""Read-only replay from power-on, real pictures. Copies memory at the start of every audio task around a trigger, then reruns each task in the
offline RSP (scripts/smp, checked against ares by smp_check.py) and keeps the derailed ones.

    python scripts/imm_tasks.py <out_dir> <workers> <index ...>
Output: <out_dir>/<name>.pkl = list of dict(vi, task, ram (zlib), dmem, imem, list, sim result, ares DMA list) and a text summary on stdout.
"""
import json
import pathlib
import pickle
import subprocess
import sys
import zlib

R = 0x00100000


def odd(d):
    """DMA entries (write, dram, sp, len, count, skip, ...) that normal microcode never makes."""
    return d[4] > 0 or (d[2] & 0x1000 and not d[0] and d[1] != 0x32C740) or (d[0] and not 0x1CE000 <= d[1] < 0x200000)


def worker(out, i):
    import rsp_vk  # noqa: F401
    from imm_survive import entries
    from n64 import N64, sym
    from smp_lib import Sim, capture
    e, first, name = entries(i, False)
    m = N64()
    m.movie(e + [R] * 5000)
    while m.polls < first - 1:
        m.frame()
    m.dma_log(True)
    caps = capture(m, 26, sym)
    dma = m.dma_log(True)
    s, keep = Sim(), []
    for c in caps:
        s.load(c["ram"], c["dmem"], c["imem"])
        s.run(0, 3000000)
        real = [d for d in dma if d[7] == c["task"] + 1 and d[6] < 0x1000]
        mine = [tuple(d[:8]) for d in s.log]
        n = next((k for k, (x, y) in enumerate(zip(real, mine)) if x[:6] != y[:6]), min(len(real), len(mine)))
        o = [k for k, d in enumerate(mine) if odd(d)]
        ro = [k for k, d in enumerate(real) if odd(d)]
        if not o and not ro and s.why == "BREAK":
            continue
        print(f"  {name} vi {c['vi']} task {c['task'] + 1} list {c['list'][0]:x}+{c['list'][1]:x} ares {len(real)} sim {len(mine)} same {n} sim stop {s.why} {s.pc:03x} instr {s.instr}")
        for k in ro[:5]:
            d = real[k]
            print(f"      ares #{k} {'W' if d[0] else 'R'} {d[1]:06x} sp {d[2]:04x} len {d[3]:03x} cnt {d[4]} skip {d[5]:03x} pc {d[6]:03x}")
        im = [d for d in real if d[2] & 0x1000 and not d[0] and d[1] != 0x32C740]
        print(f"      ares odd {len(ro)} IMEM loads {len(im)} first", [hex(d[1]) for d in im[:4]])
        c.update(name=name, sim=(s.why, s.pc, s.instr), mine=mine[:3000], real=real[:3000], same=n, ram=zlib.compress(c["ram"], 1))
        keep.append(c)
    (pathlib.Path(out) / f"{name}.pkl").write_bytes(pickle.dumps(keep))
    print("RESULT", name, "audio tasks", len(caps), "derailed", len(keep), "timer", m.u32(sym("gGlobalTimer")), "rsp halted", m.rsp_reg(33))


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], int(sys.argv[3]))
    else:
        out, n, jobs, running = sys.argv[1], int(sys.argv[2]), sys.argv[3:], []
        pathlib.Path(out).mkdir(parents=True, exist_ok=True)
        while jobs or running:
            while jobs and len(running) < n:
                i = jobs.pop(0)
                running.append((i, subprocess.Popen([sys.executable, __file__, "--worker", out, i], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)))
            i, p = running.pop(0)
            o, er = p.communicate()
            print(o.strip() or f"{i} failed " + er[-600:], flush=True)

