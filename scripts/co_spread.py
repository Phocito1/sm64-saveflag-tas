"""S-14: how far apart do two power-ons get? Plays the common part of rf_3/rf_4 (2243 polls, input only, power-on) under very small changes and notes, after the glitch level has loaded:
the video frame of the load, which of the two audio command buffers belongs to which game frame, and the sound phase (samples played minus 534.9915 per video frame, modulo 16).
    python scripts/co_spread.py <first> <step> [set of configs]     -> runs/co/spread.jsonl"""
import ctypes, json, sys, time
import n64
ROOT = n64.ROOT
B = "x4:1,x5:339"
CF = [("c0", B)] + [(f"vi{k}", f"{B},x6:{k}") for k in (1, 2, 3, 100)] + [(f"noise1_{s}", f"{B},x8:{s},x12:1") for s in range(101, 113)] + [(f"refresh_{s}", f"{B},x8:{s},x10:1") for s in range(201, 205)]
CF += [(f"ppm{k}", f"{B},x13:{k}") for k in (5, -5, 50, -50)]
LOG = ROOT / "runs/co/spread.jsonl"
if __name__ == "__main__" and len(sys.argv) == 3:
    import subprocess
    a, b = int(sys.argv[1]), int(sys.argv[2])
    for c, k in CF[a::b]:
        have = {json.loads(l)["cfg"] for l in LOG.read_text().splitlines()} if LOG.exists() else set()
        if c not in have:
            subprocess.run([sys.executable, __file__, c, k, "one"])
elif __name__ == "__main__":
    n64.DLL = ROOT / "external/n64headless_co/libn64.dll"
    S = n64.sym; t0 = time.time()
    H0 = [int(v, 16) for v in json.load(open(ROOT / "runs/library/saveflag_rf4.json"))["input"]][:2243]
    m = n64.N64(recompiler=False)
    K = lambda k, v: m.d.n64_rob_knob(ctypes.c_int(k), ctypes.c_longlong(int(v)))
    K(3, 2)
    for x in sys.argv[2].split(","):
        K(int(x.split(":")[0][1:]), int(x.split(":")[1]))
    m.movie(H0 + [0x00100000] * 100); lv = []; last = None
    while m.vi < 4000 or m.s16(S("gCurrLevelNum")) != 18:
        m.frame(); L = m.s16(S("gCurrLevelNum"))
        if L != last: lv.append((L, m.vi)); last = L
    for _ in range(24): m.frame()
    m.d.n64_rob_log(1); tot = 0; C = []; par = []
    for _ in range(40):
        m.frame(); n = m.d.n64_rob_count(); b = (ctypes.c_uint32 * (6 * max(n, 1)))(); m.d.n64_rob_get(b); m.d.n64_rob_log(1)
        for i in range(n):
            q = b[i * 6:i * 6 + 6]
            if q[0] == 4: tot += q[4] // 4
            if q[0] == 5: C.append((q[1] | q[2] << 32, tot - q[3] // 4))
        par.append((m.vi, m.u32(S("gGlobalTimer")), m.u32(S("gAudioTaskIndex")) & 1))
    vi = C[0][0]; per = 526 * 1547 * 187.5e6 / 48681818
    first = C[0]; ph = [(c - 534.9915 * round((t - first[0]) / per)) for t, c in C]
    # phase against the absolute picture grid: samples restarted at an unknown total, so use the queue: samples left at the read of the first clean frame
    r = dict(cfg=sys.argv[1], knobs=sys.argv[2], level_vi=lv[-1][1], castle_vi=[x[1] for x in lv if x[0] == 16][:1], parity=(par[0][1] * 2 + par[0][2] + sum(1 for a, b in zip(par, par[1:]) if 0)) % 2,
             pairs=par[:4], phase=round(sorted((x % 16) for x in ph)[len(ph) // 2], 2), phases=[round(x % 16, 1) for x in ph[::4]], sec=round(time.time() - t0))
    with LOG.open("a") as h: h.write(json.dumps(r) + "\n")
    print(r, flush=True)
