"""Which buttons change the picture command of the known natural trigger, without changing Mario's path? vk build, state loads
(search only), no memory written.

    python scripts/rsp_moat_buttons.py <out.jsonl>          3 processes
"""
import json
import subprocess
import sys

from rsp_moat_left import FB1, R, SHIFT, derails

BUTTONS = [("L", 0x20), ("C-up", 8), ("C-down", 4), ("C-left", 2), ("C-right", 1), ("D-up", 0x800), ("D-down", 0x400), ("D-left", 0x200),
           ("D-right", 0x100), ("START", 0x1000), ("release R", -0x10)]


def worker(path, part):
    import rsp_vk
    from n64 import N64, ROOT, sym
    from tas import Tas
    hit = Tas.load_movie(ROOT / "runs/trigger_natural.json")
    m = N64()
    base = 2404
    m.movie(hit + [R] * 600)
    states = {}
    for p in range(base, 2425):
        while m.polls < p + SHIFT:
            m.frame()
        states[p] = m.save()
    jobs = [("control", 0, 2404, 0)] + [(n, b, p, d) for n, b in BUTTONS for p in range(2404, 2425) for d in (1, 4)]
    f = open(f"{path}.{part}", "a")
    for j, (name, b, p, d) in enumerate(jobs):
        if j and j % 3 != part:
            continue
        e = list(hit) + [R] * 600
        for i in range(p + SHIFT, p + SHIFT + d):
            e[i] = e[i] | b << 16 if b >= 0 else e[i] & ~R
        m.load(states[max(base, min(p, 2420))])
        m.movie(e)
        m.dma_log(True)
        odd, first, v, frozen, last, pic = [], None, 0, 0, -1, None
        while True:
            pre = m.rdram(FB1, 0x25800)
            m.frame()
            v += 1
            for x in derails(m.dma_log(True), pre):
                if x["long"] and first is None:
                    first, pic = v, pre
                if len(odd) < 8:
                    odd.append(dict(x, v=v, poll=m.polls - SHIFT))
            t = m.u32(sym("gGlobalTimer"))
            frozen, last = (frozen + 1 if t == last else 0), t
            if frozen > 14 or first is not None and v > first + 60 or first is None and m.polls - SHIFT > 2440:
                break
        if pic is not None and p in (2404, 2412, 2420) and d == 4:
            rsp_vk.png(f"{path}_{name.replace(' ', '')}_{p}.png", 320, 240, rsp_vk.rgb16(pic))
        f.write(json.dumps(dict(button=name, poll=p, frames=d, first=first, alive=first is not None and frozen < 5, odd=odd,
                                row=pic[0x3CE6F0 - FB1:0x3CE6F0 - FB1 + 16].hex() if pic else None)) + "\n")
        f.flush()
    print("RESULT ok")


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], int(sys.argv[3]))
    else:
        ps = [subprocess.Popen([sys.executable, __file__, "--worker", sys.argv[1], str(i)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               text=True) for i in range(3)]
        for p in ps:
            o, e = p.communicate()
            if "RESULT ok" not in o:
                print("failed", e[-500:])
        import collections
        import glob
        c = collections.defaultdict(list)
        for p in glob.glob(sys.argv[1] + ".*"):
            for r in map(json.loads, open(p)):
                cmd = next(((d["cmd"], d["handler"]) for d in r["odd"] if d.get("cmd")), None)
                c[r["button"], cmd, r["first"] is not None, r["alive"]].append((r["poll"], r["frames"]))
        for k, v in sorted(c.items(), key=str):
            print(k, len(v), v[:10])
