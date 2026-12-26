"""S-17: menu heads (scripts/rf_menu.py) with the same audio buffer (gAudioTaskIndex at poll 290) in con12 and con28. States at poll 95 from power-on (L2 for the survey, input only).
    python scripts/cs_heads.py <setting> <part> <parts> [first,last of new seeds]   -> runs/cs/heads.<setting>.<part>.jsonl"""
import ctypes as C, glob, json, sys
import cs_lib as S
from cs_lib import D, sym
sys.argv, _a = sys.argv[:1], sys.argv
import rf_headrank as Q
sys.argv = _a
from rf_menu import make, P0
s, me, parts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
def order():
    """2.6 first, then heads with equal parity in most settings of S-12, then the rest"""
    H = [k for k, v in Q.H.items() if any(x["lv"] == 223 for x in v.values())]
    def key(k):
        v = Q.H[k]; t = [x["ti"] for x in v.values()]
        return (k != (2, 6), -len(v) if len(set(t)) == 1 and t[0] == 0 else 9, min(x["vi"] for x in v.values()), k)
    return sorted(H, key=key)
todo = order() if len(sys.argv) < 5 else [tuple(map(int, x.split('.'))) for x in sys.argv[4].split(',')]
had = {(j["seed"], j["i"]) for g in glob.glob(str(D / f"heads.{s}.*.jsonl")) for j in S.done(g)}
w = S.Con(s); B = w.base(make(1, 0), P0); m = w.m
o = open(D / f"heads.{s}.{me}.jsonl", "a")
for n, (sd, i) in enumerate(todo):
    if n % parts != me or (sd, i) in had: continue
    w.load(B); m.movie(make(sd, i)); m.d.n64_rob_log(1); lv, rd, v16 = None, [], None
    while m.polls < 290 and m.vi < 1400:
        m.frame()
        if lv is None and m.s16(sym("gCurrLevelNum")) == 16: lv, v16 = m.polls, m.vi
        k = m.d.n64_rob_count(); b = (C.c_uint32 * (6 * max(k, 1)))(); m.d.n64_rob_get(b); m.d.n64_rob_log(1)
        if m.polls >= 240: rd += [b[6 * z + 3] // 4 for z in range(k) if b[6 * z] == 5]
    r = dict(seed=sd, i=i, lv=lv, v16=v16, snd=m.u8(sym("gSoundMode")), poll=m.polls, vi=m.vi, ac=m.u32(sym("gAudioFrameCount")), ti=m.u32(sym("gAudioTaskIndex")), rd=rd)
    o.write(json.dumps(r) + "\n"); o.flush(); print(sd, i, lv, v16, r["vi"], r["ti"], rd[:12], flush=True)