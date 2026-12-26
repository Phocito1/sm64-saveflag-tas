"""RESEARCH ONLY (forced state, L2). Force the camera-space position used for sound panning, not the pan itself, so that
volume, reverb, frequency, envelopes and number of notes follow the game's own code. Classify what the RSP does.

    python scripts/rsp_natural.py <out.json> <first_wait> <last_wait> [mode] [frames_forced]
modes: all   every positional sound is far away
       other every positional sound except those within 4000 units (Mario's own, near the camera) is far away
One process per start frame, at most 6 at a time.
"""
import json
import subprocess
import sys

XS = [-80000, -90000, -100000, -110000, -120000, -133000, -145000, -160000, -172000, -185000, -199000, -230000, -262000,
      -300000, -330000, -400000]
GET_PAN, GET_VOL = 0x8031E4F0 + 0x1320, 0x8031E4F0 + 0x147C  # static functions, offsets from objdump of external.o
VIS = 40


def pattern(i):
    """Input held in VI i after the movie: run, jump about once per second."""
    from n64 import A
    return (A if i % 60 in range(20, 32) else 0), 0, 80


class Natural:
    def __init__(self, wait, mode="all", movie="castle_headset.json", moving=True):
        from rsp_lib import Case, RUNS
        self.c = Case(str(RUNS / movie), 1)
        self.m = self.c.m
        self.moving, self.mode = moving, mode
        for i in range(wait):
            if moving:
                self.m.pad(*pattern(i))
            self.m.frame()
        self.wait = wait
        self.state = self.m.save()

    def hooks(self, x, z=22500.0, frames=1000):
        from n64 import sym
        m, info = self.m, dict(pans=0, vols=0, bad=[], calls=0)
        start = m.vi
        banks = sym("sSoundBanks")
        far = lambda: x is not None and m.vi < start + frames
        dist = None if x is None else (x * x + z * z) ** 0.5

        def hook(pc):
            if pc == GET_VOL:
                a = banks + ((m.reg(4) & 0xFF) * 40 + (m.reg(5) & 0xFF)) * 0x1C + 0x0C
                info["skip"] = self.mode == "other" and m.f32(a) < 4000
                if far() and not info["skip"]:
                    info["vols"] += 1
                    m.wf32(a, dist)
            elif pc == GET_PAN:
                if far() and not info.get("skip"):
                    info["pans"] += 1
                    m.set_freg(12, x)
                    m.set_freg(14, z)
            else:
                info["calls"] += 1
                from rsp_lib import bitsf
                pan = bitsf(m.reg(6))
                if pan <= -0.1:
                    note = m.reg(4) & 0xFFFFFFFF
                    if len(info["bad"]) < 60:
                        info["bad"].append((m.vi - start, hex(note), round(pan, 3), round(bitsf(m.reg(5)), 1), m.u8(note) >> 7,
                                            m.u8(note) & 1, m.reg(7) & 0xFF))

        m.on_cpu([GET_VOL, GET_PAN, sym("note_set_vel_pan_reverb")], hook)
        return info


def pages(e):
    w, dram, sp, length, count, skip, pc, task = e
    out = set()
    for row in range(count + 1):
        a = dram + row * (length + 8 + skip)
        out.update(range(a >> 8, (a + length >> 8) + 1))
    return out


def worker(wait, mode, frames):
    n = Natural(wait, mode)
    m = n.m
    from n64 import sym

    def run(x):
        m.load(n.state)
        m.recompiler(cpu=False, rsp=True)
        info = n.hooks(x, frames=frames)
        m.dma_log(True)
        t0, k0, log, stamps = m.u32(sym("gGlobalTimer")), m.rsp_tasks, [], []
        for i in range(VIS):
            if n.moving:
                m.pad(*pattern(wait + i))
            m.frame()
            new = m.dma_log(True)
            log += new
            stamps += [i] * len(new)
        return dict(x=x, wait=wait, timer=m.u32(sym("gGlobalTimer")) - t0, tasks=m.rsp_tasks - k0, pc=m.rsp_reg(32),
                    halted=m.rsp_reg(33), info=info), log, stamps, k0

    ctl, clog, _, _ = run(None)
    seen = set()
    for e in clog:
        if e[0]:
            seen |= pages(e)
    imem_ok = {(e[1], e[3]) for e in clog if e[2] & 0x1000}
    rows = [dict(ctl, control=True, odd=[], n_odd=0)]
    for x in XS:
        r, log, st, k0 = run(x)
        odd = []
        for e, i in zip(log, st):
            kind = None
            if e[4]:
                kind = "LONG" + ("W" if e[0] else "R")
            elif e[2] & 0x1000 and not e[0] and (e[1], e[3]) not in imem_ok:
                kind = "IMEM"
            elif e[0] and not pages(e) <= seen:
                kind = "WRITE"
            if kind:
                odd.append((kind, i, e[1], e[2], e[3], e[4], e[5], e[6], e[7] - k0))
        rows.append(dict(r, odd=odd[:80], n_odd=len(odd)))
    print("RESULT" + json.dumps(rows))


def main():
    out, first, last = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    mode = sys.argv[4] if len(sys.argv) > 4 else "all"
    frames = sys.argv[5] if len(sys.argv) > 5 else "1000"
    waits, procs, rows = list(range(first, last + 1)), [], []
    while waits or procs:
        while waits and len(procs) < 6:
            w = waits.pop(0)
            procs.append((w, subprocess.Popen([sys.executable, __file__, "--worker", str(w), mode, frames], stdout=subprocess.PIPE,
                                              stderr=subprocess.PIPE, text=True)))
        w, p = procs.pop(0)
        o, e = p.communicate(timeout=500)
        line = [v for v in o.splitlines() if v.startswith("RESULT")]
        if line:
            rows += json.loads(line[0][6:])
        else:
            print("wait", w, "FAILED", p.returncode, e[-400:])
    json.dump(rows, open(out, "w"))
    for r in rows:
        first_odd = " ".join("%s@%d %06x<>%04x+%x*%d/%d pc%x" % (o[0], o[1], o[2], o[3], o[4], o[5], o[6], o[7]) for o in r["odd"][:4])
        bad = r["info"]["bad"]
        print(f"w{r['wait']} x{r['x']} timer+{r['timer']} tasks+{r['tasks']} pc {r['pc']:03x} h{r['halted']} pans {r['info']['pans']} "
              f"bad notes {len({b[1] for b in bad})} first {bad[0] if bad else None} odd {r['n_odd']}: {first_odd}")


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(int(sys.argv[2]), sys.argv[3], int(sys.argv[4]))
    else:
        main()
