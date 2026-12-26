"""Replay many input-only triggers from power-on with real pictures. No state loads, no memory writes, no hooks (both recompilers
on), one fresh process per input file. This is the check needed for an L3 claim.

    python scripts/rsp_poweron.py <out.jsonl> <workers> <source> [source ...]
source: a movie .json; or a .jsonl of search/mov_vc_farm.py (tail from movie poll 2191) or scripts/rsp_moat_left.py (tail from "first").
After the recorded input R stays held. Watches 120 video frames after the first long read.
"""
import json
import pathlib
import subprocess
import sys

SHIFT, R, FB1 = 59, 0x00100000, 0x3B5000


def entries(src, line):
    import m64lib
    from tas import Tas
    if src.endswith(".json"):
        e = Tas.load_movie(src)
        return e, len(e) - SHIFT - 60
    h = json.loads(open(src).read().splitlines()[line])
    first = h.get("first", 2190)
    head = m64lib.headset()
    if h.get("src") == "hit":
        head = Tas.load_movie(pathlib.Path(__file__).resolve().parents[1] / "runs/trigger_natural.json")
    e = head[:first + SHIFT] + [int(v, 16) for v in h["tail"]]
    return e, len(e) - SHIFT - 40


def worker(src, line, png):
    import rsp_vk
    from n64 import N64, sym
    from rsp_moat_left import derails
    e, watch = entries(src, line)
    m = N64()
    m.movie(e + [R] * 3000)
    while m.polls < watch + SHIFT:
        m.frame()
    m.dma_log(True)
    TIMER, OBJ, M = sym("gGlobalTimer"), sym("gMarioObject"), sym("gMarioStates")
    odd, first, frozen, last, v, xs, pic = [], None, 0, -1, 0, [], None
    while True:
        pre = m.rdram(FB1, 0x25800)
        m.frame()
        v += 1
        for d in derails(m.dma_log(True), pre):
            if d["long"] and first is None:
                first, pic, ram = v, pre, m.rdram()
            if len(odd) < 16 and first is not None:
                odd.append(dict(d, vi=m.vi, poll=m.polls - SHIFT))
        o = m.u32(OBJ)
        if 0x80000000 <= o < 0x80400000 and (not xs or xs[-1][0] != m.polls - SHIFT):
            x, z = m.f32(o + 0x54), m.f32(o + 0x5C)
            if x < -70000 and len(xs) < 12:
                xs.append((m.polls - SHIFT, round(x), round(z)))
        t = m.u32(TIMER)
        frozen, last = (frozen + 1 if t == last else 0), t
        if frozen > 30 or first is not None and v > first + 120 or first is None and v > 400:
            break
    if pic and png:
        rsp_vk.png(png + ".png", 320, 240, rsp_vk.rgb16(pic))
    print("RESULT" + json.dumps(dict(src=pathlib.Path(src).name, line=line, level=m.s16(sym("gCurrLevelNum")), act=f"{m.u32(M + 12):08x}",
                                     first=first, vi=m.vi, alive=first is not None and frozen < 5, frozen=frozen, far=xs, odd=odd)))


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], int(sys.argv[3]), sys.argv[4])
    else:
        out, n = sys.argv[1], int(sys.argv[2])
        jobs = [(s, i) for s in sys.argv[3:] for i in (range(len(open(s).read().splitlines())) if s.endswith(".jsonl") else [0])]
        running = []
        with open(out, "a") as f:
            while jobs or running:
                while jobs and len(running) < n:
                    s, i = jobs.pop(0)
                    tag = f"{out}_{pathlib.Path(s).stem}_{i}"
                    running.append((s, i, subprocess.Popen([sys.executable, __file__, "--worker", s, str(i), tag], stdout=subprocess.PIPE,
                                                           stderr=subprocess.PIPE, text=True)))
                s, i, p = running.pop(0)
                o, e = p.communicate()
                r = [q for q in o.splitlines() if q.startswith("RESULT")]
                if not r:
                    print(s, i, "failed", e[-300:])
                    continue
                f.write(r[0][6:] + "\n")
                f.flush()
                r = json.loads(r[0][6:])
                tasks = {}
                for d in r["odd"]:
                    tasks.setdefault(d["task"], d)
                print(pathlib.Path(s).name, i, "level", r["level"], "ALIVE" if r["alive"] else "hang" if r["first"] else "no derail", "far", r["far"][:3],
                      [(hex(d["end"] or 0), d.get("line"), d.get("cmd"), d.get("handler"), [hex(w[0]) for w in d["writes"][:3]], d["long"], len(d["imem"]))
                       for d in list(tasks.values())[:4]], flush=True)
