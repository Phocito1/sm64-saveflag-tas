"""Input only, from power-on, real pictures (vk build), no memory writes, no state loads, no hooks. Does the game live on after a trigger, and if not,
what is stuck?

    python scripts/imm_survive.py <workers> <vis after trigger> <index or index:stereo> ...
"""
import json
import subprocess
import sys

R = 0x00100000


def entries(i, stereo):
    import m64lib
    from n64 import ROOT
    from tas import Tas
    if i < 0:
        assert not stereo
        return Tas.load_movie(ROOT / "runs/trigger_natural.json"), 2424 + 59, "moat"
    t = json.loads((ROOT / "runs/mov_vc_trigger_list.json").read_text())["triggers"][i]
    tail = [int(v, 16) for v in t["tail"]]
    # stereo: the public movie's own menu, so 59 polls fewer in front (see verify in search/mov_verify.py)
    head = m64lib.load()[:2249 - 59] if stereo else m64lib.headset()[:2249]
    return head + tail, t["first_bad"][0] + (0 if stereo else 59), f"vc{i:02d}" + ("s" if stereo else "")


def worker(spec, vis):
    import rsp_vk  # noqa: F401
    from n64 import N64, sym
    from rsp_lib import symbolize
    i, _, st = spec.partition(":")
    e, first, name = entries(int(i), bool(st))
    m = N64()
    m.movie(e + [R] * 5000)
    while m.polls < first - 1:
        m.frame()
    G = sym("gGlobalTimer")
    t0, v0, last, live, dead = m.u32(G), m.vi, 0, 0, None
    m.dma_log(True)
    longs = 0
    for _ in range(vis):
        m.frame()
        longs += sum(1 for x in m.dma_log(True) if x[4] == 255)
        t = m.u32(G)
        if t != last:
            live, last = m.vi, t
        if m.vi - live > 40:
            dead = live
            break
    d, im = m.rsp_mem()
    ft = m.u32(sym("__osFaultedThread")) if "__osFaultedThread" in __import__("n64").symbols() else -1
    act, aud, gfx = (m.u32(sym(n)) for n in ("gActiveSPTask", "sCurrentAudioSPTask", "sCurrentDisplaySPTask"))
    print("RESULT", name, "mode", m.u8(sym("gSoundMode")), "start vi", v0, "timer", t0, "->", last, "long reads", longs,
          "ALIVE" if dead is None else f"dead since vi {dead}", "lvl", m.s16(sym("gCurrLevelNum")), "act %08x" % m.u32(sym("gMarioStates") + 12),
          "rsp pc %03x halted %d" % (m.rsp_reg(32), m.rsp_reg(33)), "task type", int.from_bytes(d[0xFC0:0xFC4], "big"),
          "faulted %x" % ft, "active %x audio %x gfx %x" % (act, aud, gfx),
          "cpu pc %s" % symbolize(m.reg(32) & 0xFFFFFFFF),
          "imem", " ".join(im[a:a + 4].hex() for a in range(max(0, m.rsp_reg(32) - 8), m.rsp_reg(32) + 12, 4)))


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], int(sys.argv[3]))
    else:
        n, vis, jobs, running = int(sys.argv[1]), sys.argv[2], sys.argv[3:], []
        while jobs or running:
            while jobs and len(running) < n:
                s = jobs.pop(0)
                running.append((s, subprocess.Popen([sys.executable, __file__, "--worker", s, vis], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)))
            s, p = running.pop(0)
            o, er = p.communicate()
            print(s, o.strip() or "failed " + er[-500:], flush=True)
