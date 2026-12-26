"""S-06: RSP state of the first derailed task from POWER-ON (fresh process per job, plain core, input only), compared with plays from save states.
    python scripts/sh_postate.py one <jobs> <i> | run <jobs> <out> <parallel> | cmp <jobs> <out> <head file ..>"""
import json, pathlib, pickle, subprocess, sys, zlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "search")]
if sys.argv[1] == "one":
    import n64
    from n64 import sym
    from sh_check import entries, R
    j = json.loads(open(sys.argv[2]).read().splitlines()[int(sys.argv[3])])
    e, m = entries(j), n64.N64()
    m.movie(e + [R] * 400)
    m.dma_log(True)
    while m.polls < len(e) + 6:
        pre = None
        if m.polls > len(e) - 12:
            pre = (m.rdram(), m.rsp_mem(), m.read(m.u32(sym("gAudioTask")), 0x50))
        m.frame()
        x = [x for x in m.dma_log(True) if x[4]]
        if x:
            pathlib.Path(sys.argv[4]).write_bytes(zlib.compress(pickle.dumps((x[0][1], pre)), 1))
            break
elif sys.argv[1] == "run":
    n, run = len(open(sys.argv[2]).read().splitlines()), []
    todo = [i for i in range(n) if not pathlib.Path(f"{sys.argv[3]}.{i}.z").exists()]
    while todo or run:
        run = [p for p in run if p.poll() is None] if len(run) >= int(sys.argv[4]) or not todo else run
        while todo and len(run) < int(sys.argv[4]):
            i = todo.pop(0)
            run.append(subprocess.Popen([sys.executable, __file__, "one", sys.argv[2], str(i), f"{sys.argv[3]}.{i}.z"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        import time
        time.sleep(.3)
else:
    import sh_lib as H
    from sh_lib import L, D
    w, E = H.World("none"), L.Eval()
    E.ev.add(*L.P_first())
    J = [json.loads(l) for l in open(sys.argv[2])]
    heads = [("gen", w.g.s[0])] + [(f, pickle.loads(zlib.decompress((D / f).read_bytes()))) for f in sys.argv[4:]]
    ok = {f: [0, 0, 0] for f, _ in heads}
    for i, j in enumerate(J):
        p = pathlib.Path(f"{sys.argv[3]}.{i}.z")
        if not p.exists():
            continue
        end, pre = pickle.loads(zlib.decompress(p.read_bytes()))
        a, k = E.add(pre)
        r = [i, "power-on", hex(end), k and k[:5]]
        for f, st in heads:
            b = w.sound(st, j["tail"])
            c, q = E.add(b[1]) if b and b[1] else (-1, None)
            r += [f, hex(b[0]) if b else None, q and q[:5]]
            ok[f][0] += b and b[0] == end
            ok[f][1] += q == k
            ok[f][2] += 1
        print(*r, flush=True)
    print(ok)
