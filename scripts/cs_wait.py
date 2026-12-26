"""S-17: does Mario repeat the way to the glitch when idle polls are put in after the start of VCUtM? Recompiler core, states, input only (L2); movement only, no sound claims.
    RF_HEAD=3.36 python scripts/cs_wait.py show | test <first poll> <last delay>"""
import os, sys, time
import cs_lib as S
from cs_lib import F, n64, sym
n64.DLL = n64.ROOT / "external/ac/plain_rr.dll"; m = n64.N64(); H = F.H0; G, LK = sym("gMarioStates"), sym("gLakituState"); t = time.time()
at = int(sys.argv[2]) if len(sys.argv) > 2 else 1912
def row(): return (hex(m.u32(G + 12)), *[round(m.f32(G + 0x3C + 4 * i), 2) for i in range(3)], round(m.f32(G + 0x54), 2), *[round(m.f32(LK + 0x8C + 4 * i), 1) for i in range(3)], m.u16(sym("gRandomSeed16")) if "gRandomSeed16" in n64.symbols() else 0)
m.movie(H + [0] * 900)
while m.polls < at: m.frame()
st = m.save(); print("vi", m.vi, "speed", round(m.vi / (time.time() - t)), flush=True)
if sys.argv[1] == "show":
    last = None
    while m.polls < 2243:
        p = m.polls; m.frame()
        if m.polls != p:
            r = row()
            if last is None or r[0] != last or m.polls % 10 == 0: print(m.polls, f"{H[m.polls]:08x}" if m.polls < len(H) else "", m.vi, r, flush=True)
            last = r[0]
else:
    ref = {}
    for d in range(0, int(sys.argv[3]) + 1):
        m.load(st); m.movie(H[:at] + [0] * d + H[at:] + [0] * 900); v0, tr = m.vi, []
        while m.polls < 2242 + d and m.vi < v0 + 2000:
            m.frame()
            if (m.polls - d) % 40 == 0 or m.polls == 2242 + d: tr.append(row())
        r = row(); same = d and sum(a[:5] == b[:5] for a, b in zip(tr, ref["tr"]))
        if d == 0: ref = dict(r=r, tr=tr, vi=m.vi)
        print(d, "vi", m.vi - v0, "SAME" if r[:5] == ref["r"][:5] else "other", r, flush=True)