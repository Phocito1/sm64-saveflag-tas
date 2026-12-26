"""Read-only replay from power-on with real pictures (vk build): no memory writes, no state loads. Stops at each "long read" of the
derailed audio RSP (SP_RD_LEN written with count 255) and keeps what the RSP has at that moment.

    python scripts/imm_capture.py <out_dir> <workers>        the 21 VCUtM triggers of runs/mov_vc_trigger_list.json and the moat one
Per case: <out_dir>/<name>.json (registers, DMEM, IMEM, hex) and <out_dir>/<name>.ram (RDRAM at the first long read) for the first
long read of up to 4 derailed tasks, plus every RSP DMA of the watched video frames.
"""
import json
import pathlib
import subprocess
import sys

R = 0x00100000


def worker(out, i):
    import rsp_vk  # noqa: F401
    import m64lib
    from n64 import N64, ROOT, sym
    from tas import Tas
    if i < 0:
        e, first, name = Tas.load_movie(ROOT / "runs/trigger_natural.json"), 2424, "moat"
    else:
        t = json.loads((ROOT / "runs/mov_vc_trigger_list.json").read_text())["triggers"][i]
        e = m64lib.headset()[:2249] + [int(v, 16) for v in t["tail"]]
        first, name = t["first_bad"][0], f"vc{i:02d}"
    m = N64()
    m.movie(e + [R] * 3000)
    while m.polls < first + 59 - 1:
        m.frame()
    m.recompiler(cpu=True, rsp=False)
    caps, tasks, st = [], set(), dict(b8=None)

    def rsp(pc, ins):
        if (ins >> 26) == 0x10 and (ins >> 21 & 31) == 4 and (ins >> 11 & 31) == 2:
            v = m.rsp_reg(ins >> 16 & 31)
            if v >> 12 & 0xFF == 255 and m.rsp_tasks not in tasks and len(caps) < 4:
                tasks.add(m.rsp_tasks)
                d, im = m.rsp_mem()
                n = len(caps)
                (pathlib.Path(out) / f"{name}_{n}.ram").write_bytes(m.rdram())
                caps.append(dict(n=n, task=m.rsp_tasks, vi=m.vi, poll=m.polls - 59, pc=pc, regs=[m.rsp_reg(k) for k in range(32)],
                                 dmem=d.hex(), imem=im.hex()))

    m.on_rsp(rsp)
    m.dma_log(True)
    log, frozen, last = [], 0, -1
    for _ in range(26):
        m.frame()
        log += [(m.vi,) + x for x in m.dma_log(True)]
        t = m.u32(sym("gGlobalTimer"))
        frozen, last = (frozen + 1 if t == last else 0), t
    keep = [x for x in log if any(c["task"] == x[8] for c in caps)][:4000]
    (pathlib.Path(out) / f"{name}.json").write_text(json.dumps(dict(name=name, caps=caps, dma=keep, frozen=frozen, vi=m.vi)))
    print("RESULT", name, "caps", [(c["task"], hex(c["regs"][28]), hex(c["regs"][27]), hex(c["pc"])) for c in caps], "frozen", frozen)


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], int(sys.argv[3]))
    else:
        out, n = sys.argv[1], int(sys.argv[2])
        pathlib.Path(out).mkdir(parents=True, exist_ok=True)
        jobs, running = list(range(-1, 21)), []
        while jobs or running:
            while jobs and len(running) < n:
                i = jobs.pop(0)
                running.append((i, subprocess.Popen([sys.executable, __file__, "--worker", out, str(i)], stdout=subprocess.PIPE,
                                                    stderr=subprocess.PIPE, text=True)))
            i, p = running.pop(0)
            o, e = p.communicate()
            print(i, o.strip() or "failed " + e[-400:], flush=True)
