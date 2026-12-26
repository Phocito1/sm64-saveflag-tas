"""How often does the game live on after a derail of the N-06 kind? From POWER-ON, input only, real pictures.
    python verify/ext_review_survive.py list                 writes runs/ext_review/surv_jobs.jsonl: all A and B pairs (random cameras, late buttons)
    python verify/ext_review_survive.py worker <i> <n>       plays every n-th of them; one process per movie; log runs/ext_review/surv_<i>.jsonl (resumable)
    python verify/ext_review_survive.py one <name>
Alive = the game timer moves again (100 ticks in 300 video frames) at some point from 600 to 5000 video frames after the first oversized DMA. "gap" = longest stand-still."""
import json
import pathlib
import subprocess
import sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
O = ROOT / "runs/ext_review"
JOBS = O / "surv_jobs.jsonl"
if sys.argv[1] == "list":
    r = [json.loads(l) for a in "BA" for l in open(ROOT / f"runs/pair/{a}_pairs.jsonl")]
    JOBS.write_text("".join(json.dumps(dict(name=j["name"], pic=j["pic"][1], tail=j["tail"])) + "\n" for j in r))
elif sys.argv[1] == "worker":
    i, n = int(sys.argv[2]), int(sys.argv[3])
    f = O / f"surv_{i}.jsonl"
    done = {json.loads(l)["name"] for l in open(f)} if f.exists() else set()
    for j in [json.loads(l) for l in open(JOBS)][i::n]:
        if j["name"] in done:
            continue
        p = subprocess.run([sys.executable, __file__, "one", j["name"]], capture_output=True, text=True, timeout=300)
        s = [l for l in p.stdout.splitlines() if l.startswith("{")]
        with open(f, "a") as o:
            o.write((s[-1] if s else json.dumps(dict(name=j["name"], error=p.stderr[-200:]))) + "\n")
else:
    import rsp_vk  # noqa: F401
    import m64lib
    from n64 import N64, sym
    j = next(q for q in map(json.loads, open(JOBS)) if q["name"] == sys.argv[2])
    e = m64lib.headset()[:2249] + [int(v, 16) for v in j["tail"]]
    m, T = N64(), sym("gGlobalTimer")
    m.movie(e + [0x00100000] * 4000)
    while m.polls < len(e) - 16:
        m.frame()
    m.dma_log(True)
    first, bad, ticks, t8 = None, set(), [], None
    while first is None and m.polls < len(e) + 20 or first is not None and m.vi < first + 5000:
        m.frame()
        for x in m.dma_log(True):
            if x[4]:
                bad.add(x[7])
                first = first or m.vi
        ticks.append(m.u32(T))
        if first and m.vi > first + 600 and ticks[-1] > ticks[-300] + 100:      # moving well for 300 frames: alive
            break
    moved = max((i for i in range(1, len(ticks)) if ticks[i] != ticks[i - 1]), default=0)
    gap = run = 0
    for i in range(1, len(ticks)):
        run = run + 1 if ticks[i] == ticks[i - 1] else 0
        gap = max(gap, run)
    print(json.dumps(dict(name=j["name"], pic=j["pic"], gap=gap, vis=len(ticks), derail=first, tasks=len(bad), alive=first is not None and len(ticks) - moved < 40,
                          stopped_after=None if first is None else m.vi - (len(ticks) - 1 - moved) - first, level=m.s16(sym("gCurrLevelNum")))))
