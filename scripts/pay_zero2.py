"""RESEARCH ONLY (forced writes, L2). Zero writes over code that runs every idle frame in Castle Grounds.

    python scripts/pay_zero2.py <near|wide> <k> <n> <seconds>      supervised: restarts after a stuck or crashed trial
near: level_update.o and level_script.o, seven lengths. wide: all main and engine code, length 0x20 (the shape of the
derailed RESAMPLE write). Starts are 8-aligned and must touch an executed word. Stops after <seconds>, says how far it got.
"""
import json
import os
import subprocess
import sys
import threading
import time
from pay_lib import *
from pay_targets import CR, W

kind, k, n, limit = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
PROG = ROOT / f"runs/pay_zero_{kind}_{k}.json"      # {next, tally}
if len(sys.argv) < 6:                                # supervisor
    PROG.write_text(json.dumps(dict(next=0, tally={})))
    end = time.time() + limit
    while time.time() < end:
        rc = subprocess.call([sys.executable, __file__, kind, str(k), str(n), str(end - time.time()), "child"])
        if rc == 0:
            break
        p = json.loads(PROG.read_text())            # the trial that broke is counted and skipped
        p["tally"]["emulator stuck or crashed"] = p["tally"].get("emulator stuck or crashed", 0) + 1
        p["next"] += 1
        PROG.write_text(json.dumps(p))
    print("part", k, "of", n, PROG.read_text())
    sys.exit()
LU = (sym("level_control_timer"), sym("lvl_play_the_end_screen_sound"))
LS = (0x8037E1A0, 0x8037E1A0 + 0x24F0)
WIDE = ((0x80246000, 0x80335000), (0x80378800, 0x8038B8A0))
m = castle(extra=60)
s = m.save()
ranges = (LU, LS) if kind == "near" else WIDE
hit = set()
m.recompiler(cpu=False, rsp=True)
m.on_cpu([a for lo, hi in ranges for a in range(lo, hi, 4)], lambda pc: hit.add(pc | 0x80000000))
m.frame(6)
m.on_cpu([], None)
m.recompiler(cpu=True, rsp=True)
lens = (0x8, 0x10, 0x20, 0x40, 0x80, 0xF0, 0x120) if kind == "near" else (0x20,)
starts = sorted({(h & ~7) - d for h in hit for d in range(0, 0x20, 8)})
todo = [(a, l) for l in lens for a in starts][k::n]
if k == 0:
    print("executed words", len(hit), "starts", len(starts), "trials in all parts", len(starts) * len(lens), flush=True)
prog = json.loads(PROG.read_text())
t0, tally, done = time.time(), prog["tally"], prog["next"]
beat = [time.time()]


def dog():
    while True:
        time.sleep(1)
        if time.time() - beat[0] > 8:
            os._exit(3)


threading.Thread(target=dog, daemon=True).start()
SEQ = sym("sCreditsSequence")
for a, l in todo[done:]:
    if time.time() - t0 > limit:
        break
    PROG.write_text(json.dumps(dict(next=done, tally=tally)))
    beat[0] = time.time()
    done += 1
    m.load(s)
    rawbytes(m, a, bytes(l))
    r = "nothing"
    for _ in range(12):
        m.frame(2)
        act = m.u32(M + 0xC)
        if m.u32(CR) == SEQ or act in (0x1918, 0x131A, 0x1909):
            r = "CREDITS"
            break
        if m.u16(0x8033B238) == 4 and m.u16(W) == 0xFFFF:
            r = "THE_END"
            break
    if r == "nothing" and (m.s16(sym("gCurrLevelNum")), m.u32(M + 0xC)) != (16, 0x0C400201):
        r = "changed"
    if r == "nothing" and m.u32(sym("gGlobalTimer")) < 1736 + 8:
        r = "hang"
    tally[r] = tally.get(r, 0) + 1
    if r in ("CREDITS", "THE_END", "changed"):
        o = obs(m)
        print(r, f"start {a:08x} len {l:#x} lvl {o['lvl']} act {o['act']} mode {o['mode']} op {o['op']} wd {o['wd']}", flush=True)
PROG.write_text(json.dumps(dict(next=done, total=len(todo), tally=tally)))
sys.stdout.flush()
os._exit(0)
