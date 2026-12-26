"""S-12 step 1: record from POWER-ON (input only): VI of every game tick, audio buffer sizes, length reads, up to the end of the head. python scripts/rf_rec.py <setting[:k=v,..]> <json with input or tail, or head> <last vi>"""
import json, pickle, sys
import rf_lib as F
from rf_lib import sym
s, src, last = sys.argv[1], sys.argv[2], int(sys.argv[3])
s, _, kn = s.partition(":")
m = F.console(s, False, [tuple(k.split("=")) for k in filter(None, kn.split(","))])
q = {} if src == "head" else json.load(open(src))
e = F.tail(q["input"]) if "input" in q else F.H0 + F.tail(q.get("tail", []))
m.movie(e + [F.R] * 4000)
import ctypes as C
rows, ev, T, LV, AC, TI = [], [], F.T, sym("gCurrLevelNum"), sym("gAudioFrameCount"), sym("gAudioTaskIndex")
m.d.n64_rob_log(1)
while m.vi < last:
    m.frame()
    rows.append((m.vi, m.polls, m.u32(T), m.s16(LV), m.u32(AC), m.u32(TI)))
    n = m.d.n64_rob_count()
    b = (C.c_uint32 * (6 * max(n, 1)))(); m.d.n64_rob_get(b); m.d.n64_rob_log(1)
    for i in range(n):
        if b[6 * i] in (4, 5):
            ev.append((b[6 * i], b[6 * i + 1] | b[6 * i + 2] << 32, b[6 * i + 3], b[6 * i + 4], b[6 * i + 5], m.vi))
pickle.dump(dict(set=sys.argv[1], src=src, rows=rows, ev=ev), open(F.D / f"rec_{sys.argv[1].replace(':', '_').replace('=', '').replace(',', '_')}_{'head' if src == 'head' else src.split('/')[-1][:-5]}.pkl", "wb"))
