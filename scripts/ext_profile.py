"""Where does the US 1 Key movie (input only, stereo, power-on) reach extreme speed or position?
    python scripts/ext_profile.py     -> runs/ext/profile.jsonl  one line per poll: poll, vi, level, area, action, x, y, z, speed, camera position"""
import json
import m64lib
from n64 import N64, ROOT, sym
m = N64(); m.movie(m64lib.load()); M, LK = sym("gMarioStates"), sym("gLakituState")
out = open(ROOT / "runs/ext/profile.jsonl", "w"); last = -1; stuck = 0
while m.polls < 7598 and stuck < 900:
    m.frame(); stuck += 1
    if m.polls == last: continue
    last, stuck = m.polls, 0
    r = [m.polls, m.vi, m.s16(sym("gCurrLevelNum")), m.s16(sym("gCurrAreaIndex")), f"{m.u32(M + 12):08x}"] + [round(m.f32(M + o), 1) for o in (0x3C, 0x40, 0x44, 0x54)] + [round(m.f32(LK + 0x8C + 4 * i)) for i in range(3)]
    print(json.dumps(r), file=out)
out.close()
rows = [json.loads(l) for l in open(ROOT / "runs/ext/profile.jsonl")]
far = [r for r in rows if max(abs(r[5]), abs(r[7])) > 32767 or abs(r[8]) > 200]
i = 0
while i < len(far):
    j = i
    while j + 1 < len(far) and far[j + 1][0] - far[j][0] < 6 and far[j + 1][2] == far[i][2]: j += 1
    s = far[i:j + 1]; print("polls", s[0][0], s[-1][0], "level", s[0][2], "n far", sum(max(abs(r[5]), abs(r[7])) > 32767 for r in s), "max |xz|", max(max(abs(r[5]), abs(r[7])) for r in s), "max speed", max(abs(r[8]) for r in s), "vi", s[0][1])
    i = j + 1
