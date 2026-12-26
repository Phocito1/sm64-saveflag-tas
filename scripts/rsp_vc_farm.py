"""Many natural VCUtM triggers with real pictures: does the game survive, which picture command runs, how close is the picture to the
six-pixel write? Uses the planner of search/mov_vc_farm.py. Input only, but tries start from a state at movie poll 2190 (search only):
replay a hit from power-on with scripts/rsp_poweron.py before claiming L3.

    python scripts/rsp_vc_farm.py <out.jsonl> <seconds> <p:seed> [p:seed ...]     one process each, at most 5; p = last long jump poll
"""
import json
import pathlib
import subprocess
import sys
import time
import zlib

R, FB1 = 0x00100000, 0x3B5000


def worker(out, seconds, p, seed):
    import random
    import rsp_vk  # noqa: F401
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "search"))
    import m64lib
    from n64 import N64, sym
    from tas import Tas
    import mov_vc_farm as F
    from rsp_moat_left import derails

    class Farm(F.Farm):
        def __init__(self):  # state made here, in this build, from power-on
            import pathlib as _  # noqa: F401
            e = m64lib.headset()
            self.t, self.e = Tas(), e
            for v in e[:F.BASE + F.SHIFT]:
                self.t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
            self.s = self.t.save()
            self.pans = []
    farm = Farm()
    m, r, f = farm.t.m, random.Random(seed * 1000 + p), open(f"{out}.{p}.{seed}", "a")
    TIMER, t0, tries, hits, alive = sym("gGlobalTimer"), time.time(), 0, 0, 0
    while time.time() - t0 < seconds:
        found = list(F.plans(r, p))
        r.shuffle(found)
        for pl in found[:6]:
            tries += 1
            k = r.choice((0, 0, 1, 2)) if pl["xs"][1] <= -79900 else 1
            try:
                res = farm.play(pl, k)
            except RuntimeError:
                continue
            if res is None or not res["longs"]:
                continue
            tail = [int(v, 16) for v in res["tail"]]
            farm.t.load(farm.s)  # second pass: same input as a movie, video frame by video frame
            m.movie(farm.t.log + tail + [R] * 2000)
            m.dma_log(True)
            odd, first, v, frozen, last, pic, xs = [], None, 0, 0, -1, b"", []
            stop = len(farm.t.log) + len(tail)
            while True:
                pre = m.rdram(FB1, 0x25800) if m.polls > stop - 30 else b""
                m.frame()
                v += 1
                for d in derails(m.dma_log(True), pre):
                    if d["long"] and first is None:
                        first, pic = v, pre
                    if first is not None and len(odd) < 16:
                        odd.append(dict(d, v=v, poll=m.polls - F.SHIFT))
                t = m.u32(TIMER)
                frozen, last = (frozen + 1 if t == last else 0), t
                if frozen > 14 or first is not None and v > first + 100 or first is None and m.polls > stop + 20:
                    break
            if first is None:
                continue
            hits += 1
            ok = frozen < 5
            alive += ok
            f.write(json.dumps(dict(seed=seed, p=p, kick=k, alive=ok, xs=pl["xs"], odd=odd, tail=res["tail"],
                                    pic=zlib.compress(pic[640 * 158:640 * 196], 9).hex())) + "\n")
            f.flush()
            if time.time() - t0 > seconds:
                break
    print(f"RESULT ok p {p} seed {seed} tries {tries} derailed {hits} alive {alive}")


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]))
    else:
        ps = [(a, subprocess.Popen([sys.executable, __file__, "--worker", sys.argv[1], sys.argv[2], *a.split(":")], stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True)) for a in sys.argv[3:8]]
        for a, p in ps:
            o, e = p.communicate()
            print([q for q in o.splitlines() if "RESULT" in q] or (a, "failed", e[-600:]), flush=True)
