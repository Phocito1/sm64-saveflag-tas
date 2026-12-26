"""S-11, RESEARCH ONLY (forced byte, L2): what comes after the Grand Star while gDebugLevelSelect is set, and the shortest way to 'The End' (stage 25).
    python scripts/ss_end.py          -> runs/ss/stagesel_theend.json (after the fight), runs/ss/direct25.json (straight from VCUtM)"""
from ss_enter import *
q = [int(v, 16) for v in json.load(open(O / "stagesel_forced.json"))["input"]]
def first(m, st, base, seqs, p0, p1, tag, name):
    for p in range(p0, p1):
        m.load(st); z = base[:p] + [0] * (p - len(base[:p])) + seqs; m.movie(z + [0] * 500); lim = p + len(seqs) + 60
        while m.polls < lim:
            m.frame()
            if m.s16(LV) == 25 and m.polls >= p + len(seqs) and m.s16(sym("gCurrAreaIndex")) == 1: break
        # accepted when the stage select has gone on (START works): the ending level resets gMarioState? use the picture level script: level stays 25 and the select screen stops reacting
        a = m.s16(LV); m.frame(30); m.pad(DD)
        if a == 25: print(tag, "first poll", p, "VI", m.vi); json.dump(dict(note="S-11, needs ONE FORCED WRITE of gDebugLevelSelect: not a run", input=[f"{v:08x}" for v in z]), open(O / name, "w")); return p
m, st = opened(); p0 = m.polls
first(m, st, e[:p0], [pad(DR | B | DU), 0, pad(B | START)], p0 - 2, p0 + 6, "direct", "direct25.json")
m.load(st); m.movie(q + [0] * 3000)
last = None
while m.vi < 8800: m.frame()
st2 = m.save(); W = [sym("gWarpTransition"), sym("sDelayedWarpOp") if "sDelayedWarpOp" in n64.symbols() else 0x8033B252]
for _ in range(400):
    m.frame(); o = (m.u16(0x8033B252), m.s16(LV), m.s16(AR), hex(m.u32(G + 12)), m.s16(F))
    if o != last: print(m.vi, m.polls, o); last = o
    if m.polls % 1000 == 0: pass
P = m.polls
first(m, st2, q, [pad(DL | A | START)], 4180, 4400, "after the star", "stagesel_theend.json")
