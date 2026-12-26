"""S-12 step 1b: heads (menu variants of runs/su/menu_fast.json) that keep the audio buffer parity equal in all settings. SEARCH ONLY (state at poll 95, L2).
    python scripts/rf_heads.py <setting> <seconds> <seed> [count]      -> runs/rf/heads.<setting>.<seed>.jsonl  {i, ok, vi, ti, reads}
Head number i of a seed is the same input in every setting (make(seed, i)). i = 0 is the plain menu."""
import json, random, sys, time
import rf_lib as F
from rf_lib import sym
import m64lib
from n64 import A, B, L as BL, R as BR, CU, CD, CL, CR, DU, DD, DL, DR
from rf_menu import make, P0


if __name__ == "__main__":
    import ctypes as C
    s, secs, seed = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
    todo = [tuple(x) for x in json.load(open(sys.argv[4][1:]))] if len(sys.argv) > 4 and sys.argv[4][0] == "@" else [(seed, i) for i in range(int(sys.argv[4]) if len(sys.argv) > 4 else 9999)]
    part = [int(x) for x in sys.argv[5].split("/")] if len(sys.argv) > 5 else (0, 1)
    t0, m = time.time(), F.console(s)
    m.movie(make(seed, 0))
    while m.polls < P0:
        m.frame()
    st = m.save()
    import glob
    out, done = F.D / f"heads.{s}.{seed}.jsonl", set()
    for g in glob.glob(str(F.D / f"heads.{s}.*.jsonl")):
        g0 = int(g.split(".")[-2])
        for l in open(g):
            if l.endswith("\n"):
                j = json.loads(l); done.add((j.get("seed", g0), j["i"]))
    todo = [x for x in todo if x not in done][part[0]::part[1]]
    with open(out, "a") as f:
        for sd, i in todo:
            if time.time() - t0 > secs:
                break
            e = make(sd, i)
            m.load(st); m.movie(e)
            m.d.n64_rob_log(1)
            lv, rd, ac0 = None, [], None
            while m.polls < 290 and m.vi < 1400:
                m.frame()
                if lv is None and m.s16(sym("gCurrLevelNum")) == 16:
                    lv = m.polls
                n = m.d.n64_rob_count(); b = (C.c_uint32 * (6 * max(n, 1)))(); m.d.n64_rob_get(b); m.d.n64_rob_log(1)
                if m.polls >= 240:
                    rd += [b[6 * k + 3] // 4 for k in range(n) if b[6 * k] == 5]
            f.write(json.dumps(dict(seed=sd, i=i, lv=lv, snd=m.u8(sym("gSoundMode")), poll=m.polls, vi=m.vi, t=m.u32(F.T), ac=m.u32(sym("gAudioFrameCount")), ti=m.u32(sym("gAudioTaskIndex")), rd=rd)) + "\n"); f.flush()
