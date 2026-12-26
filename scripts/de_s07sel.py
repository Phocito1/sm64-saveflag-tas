"""S-13, RESEARCH ONLY (forced debug byte, L2, rr): the same clock for both exits. VI where the stage select script starts and VI where the menu is usable (gCurrSaveFileNum == 4, the measure of S-11),
then stage 25 is chosen with the presses of stagesel_direct_1. Last input VI and VI where the ending script starts."""
from de_lib import *
import de_sweep as D
n64.DLL = ROOT / "external/n64headless_vk/libn64.dll"; ref = movie(ROOT / "runs/stagesel_direct_1.json"); press = [v & ~0x00100000 for v in ref[2388:2392]]
for name, lst, at in (("S-07 exit, byte forced", "runs/s07/exit_best.json", 4997), ("stagesel_direct_1, nothing forced", "runs/stagesel_direct_1.json", None))[int(sys.argv[1]):int(sys.argv[1]) + 1]:
    e = movie(ROOT / lst); e = e[:2388] if at is None else e; m = N64(); m.movie(e + [0x00100000 if at is None else 0] * 4000)
    while m.vi < (at or 4990): m.frame()
    if at: m.w32(0xA0000000 | 0x32D58C, 0xAB000000)
    scr = use = None
    while m.vi < 5400 and not use:
        m.frame(); scr = scr or (m.vi if D.where(m) == "select" else None); use = m.vi if m.s16(FILE) == 4 else None
    S, p, best = m.save(), m.polls, None
    for wait in range(0, 5):
        m.load(S); x = (e + [0x00100000 if at is None else 0] * 4000)[:p + wait] + press + [0] * 3000; m.movie(x); end = lastin = None
        while m.vi < (use or 0) + 200 and not end: m.frame(); lastin = lastin or (m.vi if m.polls >= p + wait + 4 else None); end = m.vi if D.where(m) == "ending" else None
        if end: best = (wait, "last input VI", lastin, "ending script VI", end, "stage", m.s16(LV)); break
    print(name, "| menu script", scr, "| menu usable", use, "poll", p, "|", best, flush=True)
