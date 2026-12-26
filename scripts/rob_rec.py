"""S-03: play an input list from POWER-ON in one setup of the instrumented build and record sound timing.
    python scripts/rob_rec.py <setup> <json with input or tail> <out.pkl> [last VI]
Row per VI: (vi, polls, timer, audio frame count, audio random, AI buffer lengths x3, buffer index, md5 of audio heap 0x1C1000..0x201000, md5 of Mario, level)."""
import hashlib
import json
import pickle
import sys
import time
from rob_lib import console, events, sym, HEAD, R
import m64lib

setup, src, out, end = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 5100
j = json.load(open(src))
e = m64lib.headset()[:HEAD] + [int(v, 16) for v in j["tail"]] if "tail" in j else [int(v, 16) for v in j["input"]]
t0, m = time.time(), console(setup)
m.movie(e + [R] * 5000)
S = {k: sym(k) for k in ("gGlobalTimer", "gAudioFrameCount", "gAudioRandom", "gAiBufferLengths", "gCurrAiBufferIndex", "gMarioStates", "gCurrLevelNum")}
rows, ev, odd = [], [], []
m.dma_log(True)
while m.vi < end:
    m.frame()
    ev += [(m.vi, *x) for x in events(m)]
    odd += [(m.vi, *x) for x in m.dma_log(True) if x[4]][:200 if len(odd) < 2000 else 0]
    rows.append((m.vi, m.polls, m.u32(S["gGlobalTimer"]), m.u32(S["gAudioFrameCount"]), m.u32(S["gAudioRandom"]),
                 *(m.s16(S["gAiBufferLengths"] + 2 * i) for i in range(3)), m.u32(S["gCurrAiBufferIndex"]) & 255,
                 hashlib.md5(m.rdram(0x1C1000, 0x40000)).hexdigest()[:8], hashlib.md5(m.read(S["gMarioStates"], 0x60)).hexdigest()[:8], m.s16(S["gCurrLevelNum"])))
pickle.dump(dict(setup=setup, src=src, rows=rows, ev=ev, odd=odd, seconds=time.time() - t0, block=m.rdram(0x207700, 0x20)), open(out, "wb"))
print("RESULT", setup, "vi", m.vi, "events", len(ev), "odd", [[hex(v) for v in x] for x in odd[:3]], "seconds", round(time.time() - t0, 1))
