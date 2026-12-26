"""Search with real pictures (vk build): controller inputs that make a far-left sound derail the RSP, and what the RSP then does.
Variant of search/moat_left.py. State loads are used, so a hit is a candidate only: replay it from power-on with
scripts/rsp_nat_replay.py before claiming L3. No memory is written.

    python scripts/rsp_moat_left.py <seconds> <out.jsonl> <seed> [seed ...]      one process per seed, at most 6
"""
import json
import math
import random
import subprocess
import sys
import time

SHIFT, R, FB1 = 59, 0x00100000, 0x3B5000
WATCH = 90   # video frames watched after the first long read


def derails(log, pre):
    """Split the DMA log of one video frame into odd tasks. `pre` is framebuffer 1 at the start of that frame."""
    out = {}
    for w, dram, sp, ln, cnt, skip, pc, task in log:
        d = out.setdefault(task, dict(task=task, end=None, long=0, writes=[], imem=[]))
        if cnt:
            d["long"] += 1
        if not w and cnt == 255 and sp == 0x380 and d["end"] is None and 0x1CE000 <= dram < 0x1D8000:
            d["end"] = dram
            r = d["row"] = dram + 255 * (ln + 8 + skip)
            px = lambda o: pre[r - FB1 + o:r - FB1 + o + 2].hex()
            if FB1 <= r and r + 0x1000 <= FB1 + len(pre):
                w0 = pre[r - FB1:r - FB1 + 8].hex()
                d.update(line=(r - FB1) // 640, x=(r - FB1) % 640 // 2, cmd=w0, handler=px(0xC90 + 2 * (int(w0[:2], 16) & 0x7F)),
                         buf=[px(0xFE0), px(0xFE2), px(0xFE4)])
        if w and not 0x1C1000 <= dram < 0x246000 and len(d["writes"]) < 12:
            d["writes"].append((dram, sp, ln + 8, cnt + 1, skip, d["end"] is not None))
        if not w and sp & 0x1000 and not 0x32B260 <= dram < 0x32D700 and len(d["imem"]) < 4:
            d["imem"].append((dram, sp, ln + 8, cnt + 1))
    return [d for d in out.values() if d["long"] or d["writes"] or d["imem"]]


def worker(seconds, path, seed):
    import rsp_vk  # noqa: F401
    import m64lib
    from n64 import A, B, Z, N64, ROOT, pad, sym
    from tas import Tas
    rng, m = random.Random(seed), N64()
    OBJ, TIMER, M = sym("gMarioObject"), sym("gGlobalTimer"), sym("gMarioStates")
    hit = Tas.load_movie(ROOT / "runs/trigger_natural.json")
    base = m64lib.headset()
    states = {}
    for name, e, polls in (("movie", base, range(2404, 2417, 2)), ("hit", hit, range(2406, 2421))):
        m.movie(e + [R] * 500)
        if name == "hit":
            m.load(states["movie", 2404][0])
            m.movie(e + [R] * 500)
        for p in polls:
            while m.polls < p + SHIFT:
                m.frame()
            states[name, p] = (m.save(), e[:p + SHIFT])
    keys, f = list(states), open(f"{path}.{seed}", "a")
    trials = hits = alive = 0
    t0 = time.time()
    while time.time() - t0 < seconds:
        trials += 1
        k = rng.choice([q for q in keys if q[0] == ("hit" if rng.random() < .7 else "movie")])
        tail, aim, n_tail = [], rng.random() * 2 * math.pi, 2437 - k[1]
        while len(tail) < n_tail:
            n = rng.choice((1, 1, 1, 2, 3, 5))
            if rng.random() >= .6:
                aim = rng.random() * 2 * math.pi
            mag = rng.choice((0, 128, 128, 128, 60))
            x, y = (max(-128, min(127, round(mag * g(aim)))) for g in (math.cos, math.sin))
            v = pad(rng.choice((0, 0, A, A, A, B, Z, Z | A)), x, y) | R
            tail += [v if j == 0 or rng.random() < .5 else v & 0x3FFFFFFF for j in range(n)]
        known = hit[k[1] + SHIFT:2437 + SHIFT]
        known += [R] * (n_tail - len(known))
        how = "random"
        if trials % 60 == 1:  # check that the pictures are still right (the RDP model can crash for good)
            k, how = ("hit", 2415), "sentinel"
            tail = hit[2415 + SHIFT:2437 + SHIFT]
            n_tail = len(tail)
        elif k[0] == "hit":
            if rng.random() < .6:  # known tail with one to three polls changed
                how, tail, r = "perturb", known, tail
                for _ in range(rng.randint(1, 3)):
                    i = rng.randrange(max(1, 2426 - k[1]))
                    if rng.random() < .5:
                        tail[i] = r[i]
                    else:
                        d = lambda s: (s + rng.choice((-40, -20, -10, -5, -2, -1, 1, 2, 5, 10, 20, 40)) & 0xFF)
                        tail[i] = tail[i] & 0xFFFF0000 | d(tail[i] >> 8 & 0xFF) << 8 | d(tail[i] & 0xFF)
            else:
                how, keep = "keep", rng.randint(0, 2425 - k[1])
                tail[:keep] = known[:keep]
        tail = tail[:n_tail]
        state, head = states[k]
        m.load(state)
        m.movie(head + tail + [R] * 400)
        m.dma_log(True)
        odd, first, frozen, last, low, where = [], None, 0, -1, 0.0, None
        v = 0
        while True:
            pre = m.rdram(FB1, 0x25800) if low <= -79200 or odd else b""
            m.frame()
            v += 1
            log = m.dma_log(True)
            if any(e[4] for e in log) or odd:
                for d in derails(log, pre):
                    if len(odd) < 12:
                        odd.append(dict(d, v=v, poll=m.polls - SHIFT))
                if odd and first is None:
                    first, where = v, (round(low), m.polls - SHIFT)
            t = m.u32(TIMER)
            frozen = frozen + 1 if t == last else 0
            last = t
            o = m.u32(OBJ)
            if 0x80000000 <= o < 0x80400000:
                z = m.f32(o + 0x5C)
                x = m.f32(o + 0x54)
                if abs(z) >= 22000 and x < low and first is None:
                    low = x
            if frozen > 14 or first is not None and v > first + WATCH or first is None and m.polls - SHIFT > 2437:
                break
        if how == "sentinel" and (first is None or odd[0].get("cmd") != "52db529b5add5adb"):
            print("sentinel failed, stopping: pictures no longer valid after trial", trials)
            break
        if first is None or how == "sentinel":
            continue
        ok = frozen < 5
        hits += 1
        alive += ok
        print(json.dumps(dict(seed=seed, trial=trials, how=how, src=k[0], first=k[1], low_x=where[0], at=where[1], alive=ok, frozen=frozen,
                              act=f"{m.u32(M + 12):08x}", derailed=len({d["task"] for d in odd}), odd=odd, tail=[f"{q:08x}" for q in tail])),
              file=f, flush=True)
    print(f"RESULT ok seed {seed} trials {trials} derailed {hits} alive {alive}")


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(float(sys.argv[2]), sys.argv[3], int(sys.argv[4]))
    else:
        ps = [(s, subprocess.Popen([sys.executable, __file__, "--worker", sys.argv[1], sys.argv[2], s], stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True)) for s in sys.argv[3:9]]
        for s, p in ps:
            o, e = p.communicate()
            print(o.strip() or f"seed {s} failed {e[-500:]}", flush=True)
