"""S-09 step 1: record one input from POWER-ON in one CPU/RSP setting (input only, no state, no RAM write), rob build with event log.
    python scripts/ac_cap.py <rr|ii|ri|ir>[:knobs] <json with tail> <out.pkl>
Keeps: all audio buffer sizes and length reads, every audio command list from poll 2200 on, and full memory at the start of the video frame of the first derailed task."""
import json, pickle, sys, zlib
from rob_lib import console, events, sym
import m64lib
setup, src, out = sys.argv[1:4]
j = json.load(open(src))
e = m64lib.headset()[:2249] + [int(v, 16) for v in j["tail"]] + [0x00100000] * 400
n = len(e) - 400
m = console(setup, log=True)
m.movie(e)
AT = sym("gAudioTask")
ev, lists, seen, fr, first, T = [], [], None, [], None, sym("gGlobalTimer")
while m.polls < n + 12:
    snap = None
    if m.polls >= n - 14 and first is None:
        snap = (m.rdram(), m.rsp_mem(), m.read(m.u32(AT), 0x50))
    m.frame()
    if m.vi % 50 == 0 or m.polls > 2190:
        ev += [(*q, m.vi) for q in events(m) if q[0] in (1, 2, 4, 5)]
    if m.polls == 2190 and not fr:
        m.dma_log(True)
    fr.append((m.vi, m.polls, m.u32(T)))
    if m.polls >= 2200:
        t = m.u32(AT)
        if t:
            a, s = m.u32(t + 0x30), m.u32(t + 0x34)
            if 0x80000000 < a < 0x80400000 and 0 < s < 0x4000:
                lists.append((m.vi, m.polls, m.u32(T), a, s, m.read(a, s), m.u32(sym("gAudioFrameCount")), m.u32(sym("gAudioRandom"))))
        d = m.dma_log(True)
        odd = [x for x in d if x[4]]
        if odd and first is None:
            k = odd[0][7]
            first = dict(vi=m.vi, poll=m.polls, timer=m.u32(T), odd=odd[0], dma=[x for x in d if x[7] == k], snap=snap, after=m.rsp_mem(), save=m.rdram(0x2076F0, 0x40))
pickle.dump(dict(setup=setup, src=src, ev=ev, lists=lists, fr=fr, first=first), open(out, "wb"))
f = first
print(setup, src, "derail", f and (f["vi"], f["poll"], f["timer"], [hex(v) for v in f["odd"]], len(f["dma"]), f["save"].hex()), flush=True)
