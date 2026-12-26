"""N-06 offline model. Rebuilds the start of the derailed audio task from a pair_run.py record and runs it in scripts/pool's RSP interpreter.
    python scripts/pair_model.py <pkl> ...      check: real picture + real sound of the same run, compared with ares DMA for DMA"""
import pathlib
import pickle
import struct
import sys
import zlib
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "pool")]
from check import Sim
from smp_lib import BOOT

FB1, FBN = 0x3B5000, 0x25800


def start(rec):
    """(rdram, dmem, imem) as the audio task sees them at PC 0."""
    p = rec["pre"]
    ram = p["ram"] if len(p["ram"]) == 0x400000 else zlib.decompress(p["ram"])
    d, im = p["dmem"]
    w = list(struct.unpack(">16I", p["ost"][:64]))
    for i in (4, 6, 8, 10, 11, 12, 14):
        w[i] &= 0xFFFFFF if w[i] else 0
    d = d[:0xFC0] + struct.pack(">16I", *w)
    return ram, d, BOOT + im[len(BOOT):], (w[12], w[13])


def writes(log):
    """All writes after the first list-end read (count 255 into DMEM 0x380): (address, bytes, count)."""
    k = next((i for i, x in enumerate(log) if x[4] == 255 and not x[0] and x[2] == 0x380), None)
    if k is None:
        k = next((i for i, x in enumerate(log) if x[4]), None)
        return None, [] if k is None else [(x[1], x[3] + 8, x[4]) for x in log[k:] if x[0]]
    return log[k][1], [(x[1], x[3] + 8, x[4]) for x in log[k:] if x[0]]


def simulate(sim, ram, d, im, limit=1500000):
    sim.load(ram, d, im)
    sim.run(0, limit)
    return sim.log


if __name__ == "__main__":
    s, ok, n, first, endok = Sim(), 0, 0, 0, 0
    for f in sys.argv[1:]:
        r = pickle.load(open(f, "rb"))
        if not r["derail"]:
            continue
        ram, d, im, lst = start(r)
        log = simulate(s, ram, d, im)
        real, mine = [tuple(x[:6]) for x in r["pre"]["dma"]], [tuple(x[:6]) for x in log]
        m = min(len(real), len(mine))
        k = next((i for i in range(m) if real[i] != mine[i]), m)
        n += 1
        same = k == len(real) == len(mine) or (k == m and (s.why == "LIMIT" or len(real) >= 4000))
        a, b = writes(real), writes(mine)
        ok += same
        first += a[1][:1] == b[1][:1]
        endok += a[0] == b[0]
        print(r["name"], "list", hex(lst[0]), lst[1], "ares", len(real), "sim", len(mine), "same", k, "OK" if same else "DIFF", s.why, "end", hex(a[0] or 0), hex(b[0] or 0),
              "ares wr", [(hex(x), l, c) for x, l, c in a[1][:3]], "sim wr", [(hex(x), l, c) for x, l, c in b[1][:3]], "skipped", s.bad, s.vbad)
        if not same:
            print("   ares", [tuple(map(hex, x)) for x in real[max(k - 1, 0):k + 2]], "\n   sim ", [tuple(map(hex, x)) for x in mine[max(k - 1, 0):k + 2]])
    print("tasks", n, "all DMAs equal", ok, "list end equal", endok, "first write equal", first)
