"""RESEARCH ONLY (pixels poked, L2). Every possible handler address for the picture command of a natural trigger.

Plays an input-only trigger from power-on in the plain build, saves the state one video frame before the list-end read, then for each
of the 1024 RSP instruction addresses pokes a picture row whose handler pixel points there and lets the real microcode run.
The other pixels are: random (several seeds), all black (0x0001), or a real row taken from a vk run.
    python scripts/rsp_targets.py <movie.json> <out.json> [real_row.bin]        5 processes
"""
import ctypes
import json
import pathlib
import random
import struct
import subprocess
import sys

SHIFT, R = 59, 0x00100000


def fills(real):
    out = [("rand%d" % s, None) for s in range(6)] + [("black", b"\0\1" * 2048), ("brick", bytes.fromhex("52515a51") * 1024)]
    if real:
        out.append(("real", pathlib.Path(real).read_bytes()[:4096]))
    return out


def worker(movie, part, real):
    from n64 import N64
    from tas import Tas
    e = Tas.load_movie(movie)
    m = N64()
    m.movie(e + [R] * 600)
    while m.polls < len(e) - 70:
        m.frame()
    m.dma_log(True)
    while True:
        s = m.save()
        m.frame()
        hit = [x for x in m.dma_log(True) if x[4] == 255 and x[2] == 0x380]
        if hit:
            break
    row = hit[0][1] + 255 * (hit[0][3] + 8 + hit[0][5])
    w32, out = m.d.n64_w32, []
    for i in range(1024):
        if i % 5 != part:
            continue
        t = i * 4
        for name, base in fills(real):
            rnd = random.Random(f"{name}/{t}")
            if base is None:
                d = bytearray(b"".join(struct.pack(">H", rnd.getrandbits(16) | 1) for _ in range(2048)))
            else:
                d = bytearray(base)
            slot = 0xC90 + 2 * (d[0] & 0x7F)
            pix = rnd.getrandbits(4) << 12 | t | 1 if base is None else t | 1
            struct.pack_into(">H", d, slot, pix)
            m.load(s)
            m.dma_log(True)
            for k, w in enumerate(struct.unpack(">1024I", d)):
                w32(ctypes.c_uint32(0xA0000000 | row + 4 * k), ctypes.c_uint32(w))
            log = []
            for _ in range(2):
                m.frame()
                log += m.dma_log(True)
            j = next((j for j, x in enumerate(log) if x[4] == 255 and x[2] == 0x380 and not x[0]), None)
            if j is None:
                continue
            task = log[j][7]
            mine = [x for x in log[j + 1:] if x[7] == task and x[6] < 0x1000]
            u32 = lambda a: struct.unpack_from(">I", d, (a - 0x380) & 0xFFF)[0]
            w1 = u32(0x384)
            info = dict(w1=w1, seg=u32(0x320 + (w1 >> 24) * 4 & 0xFFC), fd0=u32(0xFD0), pix=pix)
            out.append((t, name, int(any(x[7] > task for x in log)), [x[1:6] for x in mine if x[0]][:3], [x[1:6] for x in mine if not x[0]][:3], info))
    print("RESULT" + json.dumps(dict(row=row, end=hit[0][1], out=out)))


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], int(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else None)
    else:
        ps = [subprocess.Popen([sys.executable, __file__, "--worker", sys.argv[1], str(i)] + sys.argv[3:4], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True) for i in range(5)]
        rows, meta = [], None
        for p in ps:
            o, e = p.communicate()
            line = [q for q in o.splitlines() if q.startswith("RESULT")]
            if not line:
                print("failed", e[-400:])
                continue
            j = json.loads(line[0][6:])
            rows += j["out"]
            meta = (j["row"], j["end"])
        json.dump(dict(meta=meta, out=sorted(rows)), open(sys.argv[2], "w"))
        print("rows", len(rows), "row address", hex(meta[0]), "list end", hex(meta[1]))
