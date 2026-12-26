"""S-06: what does a tail do from POWER-ON up to the first derailed task? Fresh process, input only, no state.   python scripts/sh_truth.py run <jobs.jsonl> <out.jsonl> <parallel> [plain]    (jobs: lines with "tail")
Used to test whether plays from save states give the same sound."""
import json, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "search")]
if sys.argv[1] == "one":
    import n64
    if "plain" not in sys.argv:
        import rsp_vk  # noqa: F401
    from sh_check import entries, R
    j = json.loads(open(sys.argv[2]).read().splitlines()[int(sys.argv[3])])
    e, m, r, k = entries(j), n64.N64(), None, None
    m.movie(e + [R] * 400)
    m.dma_log(True)
    wr = []
    while m.polls < len(e) + 6 and r is None:
        m.frame()
        for x in m.dma_log(True):
            if x[4] and r is None:
                r, k = x[1], x[7]
            if r is not None and x[0] and x[7] == k and len(wr) < 4:
                wr.append(x[1:2] + (x[3] + 8, x[4]))
    print("T " + json.dumps(dict(i=int(sys.argv[3]), end=r, vi=m.vi, wr=wr)))
else:
    src, out, par = sys.argv[2], sys.argv[3], int(sys.argv[4])
    n, run = len(open(src).read().splitlines()), []
    have = {json.loads(l)["i"] for l in open(out)} if pathlib.Path(out).exists() else set()
    todo = [i for i in range(n) if i not in have]
    while todo or run:
        while todo and len(run) < par:
            run.append(subprocess.Popen([sys.executable, __file__, "one", src, str(todo.pop(0))] + sys.argv[5:6], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True))
        o = run.pop(0).communicate()[0]
        for l in o.splitlines():
            if l.startswith("T "):
                open(out, "a").write(l[2:] + "\n")
