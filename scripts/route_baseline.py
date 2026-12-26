"""Baseline (US 1 Key movie with the headset menu in front) in the picture build. Writes one line per controller poll and the milestones.
    python scripts/route_baseline.py <out prefix>        input only, power-on, no RAM write"""
import sys
from route_lib import *
out = RUN / sys.argv[1]
mv = m64lib.headset()
last = max(i for i, v in enumerate(mv) if v) + 1
p = Play(); m = p.m
m.movie(mv)
log = open(str(out) + "_trace.txt", "w"); ms = open(str(out) + "_miles.txt", "w")
prev = None; polls = 0; act0 = 0; cred = sym("gCurrCreditsEntry")
print(f"entries {len(mv)} last non-zero input is entry {last}", file=ms, flush=True)
want = {5165, 5401, 5720, 5721, 6560, 6561}
seen = set()
while m.vi < 20000:
    m.frame()
    if m.polls == polls: continue
    polls = m.polls
    k = p.lvl, p.area
    if k != prev:
        print("level", p.info(), "rng", hex(p.rng), file=ms, flush=True); prev = k
        if polls > 5000: p.log = mv[:polls]; p.dump(f"base_{k[0]}_{k[1]}_{polls}")
    a = p.act
    if a != act0 and a in (0x1909, 0x1302, 0x132E, 0x1320, 0x1321, 0x390, 0x392): print("action", p.info(), file=ms, flush=True)
    act0 = a
    if polls == last: print("LAST INPUT", p.info(), file=ms, flush=True)
    if polls > 5100: print(polls, f"{mv[polls-1] if polls <= len(mv) else 0:08x}", hex(p.rng), p.info(), file=log)
    if m.u32(cred): print("CREDITS", p.info(), file=ms, flush=True); break
