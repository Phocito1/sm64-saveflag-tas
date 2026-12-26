"""Read-only: level and area timeline of the working baseline (US 1 Key movie with our headset menu in front), plain build."""
import m64lib
from n64 import N64, sym
m = N64(); e = m64lib.headset(); m.movie(e); last = None
f = open("runs/tol/timeline.txt", "w")
while m.polls < len(e):
    m.frame()
    k = (m.s16(sym("gCurrLevelNum")), m.s16(sym("gCurrAreaIndex")), m.read(sym("gSaveBuffer") + 8, 4).hex())
    if k != last:
        M = sym("gMarioStates")
        print("vi", m.vi, "poll", m.polls, "level", k[0], "area", k[1], "flags", k[2], "pos", [round(m.f32(M + 0x3C + 4 * i)) for i in range(3)], f"act {m.u32(M+12):08x}", file=f, flush=True)
        last = k
print("end vi", m.vi, "polls", m.polls, file=f)
