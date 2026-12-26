"""RESEARCH ONLY (L2: one forced 0x20-byte write; all input is the movie's own). Do junk save flags survive to the ending?
The US 1 Key movie (headset menu in front) runs from power-on; at the given poll (5200 = lobby before the key 2 door, 5730 = Bowser in the Sky) junk is written through the uncached alias.
Then the movie's own input goes on. Reports each new level/area, Grand Star action, credits pointer, freeze.
    python verify/novel_junkflags.py <log> <vk 0|1> <poll> <case> [case ...]     case = none | clear | START:SEED (random bytes)"""
import pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import n64
if sys.argv[2] == "1": n64.DLL = n64.ROOT / "external/n64headless_vk/libn64.dll"
import m64lib
from n64 import N64, sym
out = open(sys.argv[1], "a"); m = N64(); e = m64lib.headset(); m.movie(e + [0] * 4000)
W = int(sys.argv[3])
while m.polls < W: m.frame()
s = m.save()
LV, AR, T, CR, M, SV = (sym(x) for x in ("gCurrLevelNum", "gCurrAreaIndex", "gGlobalTimer", "gCurrCreditsEntry", "gMarioStates", "gSaveBuffer"))
for case in sys.argv[4:]:
    m.load(s); m.movie(e + [0] * 4000)
    if case == "clear": w = (SV + 8, bytes(4))
    elif case != "none":
        a, q = case.split(":"); w = (int(a, 16) | 0x80000000, random.Random(int(q)).randbytes(32))
    if case != "none":
        for i in range(0, len(w[1]), 4): m.w32(w[0] + i | 0xA0000000, int.from_bytes(w[1][i:i + 4], "big"))
    fl = m.read(SV + 8, 28); path, last, fr, star, cr = [], 0, 0, None, None
    while m.vi < 19500 and fr < 90 and cr is None:
        m.frame(); t = m.u32(T); fr = fr + 1 if t == last else 0; last = t
        k = f"{m.s16(LV)}:{m.s16(AR)}"
        if not path or path[-1].split("@")[0] != k: path.append(f"{k}@{m.vi}")
        if star is None and m.u32(M + 12) == 0x1909: star = m.vi
        if m.u32(CR): cr = m.vi
    print(case, "flags+stars", fl.hex(), "key2", bool(fl[3] & 0xA0), "| path", " ".join(path), "| grand star", star, "credits", cr, "FROZEN" if fr >= 90 else "", "end vi", m.vi, "act", hex(m.u32(M + 12)), file=out, flush=True)

