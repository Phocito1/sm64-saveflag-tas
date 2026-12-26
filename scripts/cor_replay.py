"""Replay one fuzz trial: python scripts/cor_replay.py <jsonl name> <n>   shows progress and, on a stop, the CPU state."""
import json, random, sys, re
import numpy as np
from cor_lib import RUNS, Cor, read
from cor_syms import addr, name
src = open(RUNS.parent.parent / "scripts/cor_fuzz.py").read()
ns = {"random": random}; exec("from far_lib import random_inputs\nfrom n64 import START, Z, A, R, pad\n" + src[src.index("def tail"):src.index("n = 0\nwhile")], ns)
r = [json.loads(l) for l in open(RUNS / sys.argv[1])]; r = next(x for x in r if x["n"] == int(sys.argv[2]))
c = Cor(); c.frame(5); c.reset_keys(np.load(RUNS / "keys_movie.npy")); c.back(read(RUNS / f"st_{r['state']}.bin")); c.on(False); c.events()
t = ns["tail"](r["kind"], 200, r["s"]); c.movie([0] * c.polls + t + [0] * 9999)
if r["forced"]: print("trial was forced", r["forced"])
G = addr("gGlobalTimer"); last = -1; st = 0; p0 = c.polls
for v in range(700):
    c.frame(); g = c.u32(G); st = st + 1 if g == last else 0; last = g
    if v % 40 == 0 or st == 60: print(v, "polls", c.polls - p0, "timer", g, "level", c.s16(addr("gCurrLevelNum")), "area", c.s16(addr("gCurrAreaIndex")), "action %08x" % c.u32(addr("gMarioStates") + 12), "play", c.s16(addr("sCurrPlayMode")), "warp", c.s16(addr("sDelayedWarpOp")), "stuck", st, "pc", name(c.pc()) if hasattr(c, "pc") else "")
for e in c.events()[-12:]: print(e)
