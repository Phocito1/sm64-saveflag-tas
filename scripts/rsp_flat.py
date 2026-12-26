"""RESEARCH ONLY (pixels poked, L2). If the picture row that the derailed RSP reads were one flat colour, what would the RSP do?

Plays the natural trigger from power-on in the plain build, saves the state one video frame before the first long read, then for
every 16-bit pixel value fills framebuffer 1 lines 155 to 200 with it and runs two video frames.
    python scripts/rsp_flat.py <out.json> [step]        5 processes; step 2 tests odd values only (coverage bit set)
"""
import ctypes
import json
import subprocess
import sys

SHIFT, R, FB1 = 59, 0x00100000, 0x3B5000


def worker(part, parts, step):
    from n64 import N64, ROOT
    from tas import Tas
    hit = Tas.load_movie(ROOT / "runs/trigger_natural.json")
    m = N64()
    m.movie(hit + [R] * 600)
    while m.polls < 2424 + SHIFT:
        m.frame()
    m.dma_log(True)
    while True:
        s = m.save()
        m.frame()
        if any(e[4] == 255 and e[2] == 0x380 for e in m.dma_log(True)):
            break
    w32, out = m.d.n64_w32, []
    lo, hi = 0x3CE6F0, 0x3CE6F0 + 0x1000
    for v in range(1 if step == 2 else 0, 65536, step):
        if v // step % parts != part:
            continue
        m.load(s)
        m.dma_log(True)
        w = ctypes.c_uint32(v << 16 | v)
        for a in range(0xA0000000 | lo, 0xA0000000 | hi, 4):
            w32(ctypes.c_uint32(a), w)
        log = []
        for _ in range(2):
            m.frame()
            log += m.dma_log(True)
        i = next(i for i, e in enumerate(log) if e[4] == 255 and e[2] == 0x380 and not e[0])
        task = log[i][7]
        mine = [e for e in log[i + 1:] if e[7] == task and e[6] < 0x1000]
        done = any(e[7] > task for e in log)
        writes = [e[1:6] for e in mine if e[0]]
        imem = [e[1:6] for e in mine if not e[0] and e[2] & 0x1000]
        reads = sum(not e[0] for e in mine)
        out.append((v, int(done), reads, writes[:3], imem[:2]))
    print("RESULT" + json.dumps(out))


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(int(sys.argv[2]), 5, int(sys.argv[3]))
    else:
        step = sys.argv[2] if len(sys.argv) > 2 else "2"
        ps = [subprocess.Popen([sys.executable, __file__, "--worker", str(i), step], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
              for i in range(5)]
        rows = []
        for p in ps:
            o, e = p.communicate()
            line = [q for q in o.splitlines() if q.startswith("RESULT")]
            if line:
                rows += json.loads(line[0][6:])
            else:
                print("failed", e[-400:])
        json.dump(sorted(rows), open(sys.argv[1], "w"))
        print(len(rows), "values, task ended:", sum(r[1] for r in rows), "ended without stray DMA:", sum(r[1] and not r[2] and not r[3] for r in rows))
