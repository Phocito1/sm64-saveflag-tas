"""Read-only replay from power-on with real pictures (no memory writes, no state loads). Keeps every audio task around the derail:
the full RDRAM for tasks that hold an oversized command or made an odd DMA, the audio heap (0x1CE000-0x200000) for the others, and the
RSP DMA list ares made. Polls can be changed: 'poll:value' pairs (hex value) replace entries of the movie.

    python scripts/pool/cap.py <out_dir> <workers> <source.jsonl> <line,line,..|all> [tag=poll:value,poll:value ...]
"""
import json
import pathlib
import pickle
import subprocess
import sys
import zlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
SHIFT, R = 59, 0x00100000


def worker(out, src, line, tag, edits):
    import rsp_vk  # noqa: F401
    from n64 import N64, sym
    from rsp_poweron import entries
    from smp_lib import capture
    e, watch = entries(src, line)
    e = e + [R] * 3000
    for x in edits:
        p, v = x.split(":")
        e[int(p) + SHIFT] = int(v, 16)
    m = N64()
    m.movie(e)
    while m.polls < watch + SHIFT:
        m.frame()
    m.dma_log(True)
    keep, first, seen = [], None, 0
    heaps = []
    for v in range(240):
        cs = capture(m, 1, sym)
        log = m.dma_log(True)
        for c in cs:
            d = [x[:7] for x in log if x[7] == c["task"] + 1 and x[6] < 0x1000]
            odd = any(x[4] or (x[2] & 0x1000 and not x[0] and not 0x32B260 <= x[1] < 0x32D700) for x in d)
            a, n = c["list"]
            import struct
            big = any(b & 0xFFFF > 0x600 and ((w >> 24 == 8 and not w >> 16 & 8) or w >> 24 in (2, 10)) for w, b in struct.iter_unpack(">II", c["ram"][a:a + n]))
            heaps = heaps[-24:]; heaps.append((c["vi"], c["task"] + 1, zlib.compress(c["ram"][0x1CE000:0x200000], 1)))
            if odd or big:
                first = first if first is not None else v
                if len(keep) < 12:
                    keep.append(dict(c, ram=zlib.compress(c["ram"], 1), dma=d[:4000], ndma=len(d), odd=odd, big=big, name=f"{pathlib.Path(src).stem[-9:]}_{line}{tag}"))
        if first is not None and v > first + 16:
            break
    t0 = m.u32(sym("gGlobalTimer"))
    m.on_cpu([], None)
    m.recompiler(cpu=True, rsp=True)
    m.frame(60)
    alive = m.u32(sym("gGlobalTimer")) - t0 > 20
    f = pathlib.Path(out) / f"{pathlib.Path(src).stem}_{line}{tag}.pkl"
    f.write_bytes(pickle.dumps(dict(src=src, line=line, tag=tag, alive=alive, tasks=keep, heaps=heaps)))
    print("RESULT", f.name, "alive" if alive else "hang", [(c["vi"], c["task"] + 1, c["ndma"], int(c["odd"]), int(c["big"])) for c in keep], flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5], sys.argv[6:])
    else:
        out, n, src, lines = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
        pathlib.Path(out).mkdir(parents=True, exist_ok=True)
        N = len(open(src).read().splitlines()) if src.endswith(".jsonl") else 1
        lines = range(N) if lines == "all" else [int(x) for x in lines.split(",")]
        var = [(("_" + a.split("=")[0]) if a.split("=")[0] else "", a.split("=")[1].split(",")) for a in sys.argv[5:]] or [("", [])]
        jobs, running = [(l, t, e) for l in lines for t, e in var], []
        jobs = [j for j in jobs if not (pathlib.Path(out) / f"{pathlib.Path(src).stem}_{j[0]}{j[1]}.pkl").exists()]
        while jobs or running:
            while jobs and len(running) < n:
                l, t, e = jobs.pop(0)
                running.append((l, subprocess.Popen([sys.executable, __file__, "--worker", out, src, str(l), t, *e], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)))
            l, p = running.pop(0)
            o, er = p.communicate()
            print("\n".join(q for q in o.splitlines() if q.startswith("RESULT")) or f"{l} failed " + er[-600:], flush=True)
