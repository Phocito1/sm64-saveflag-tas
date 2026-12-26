"""S-20 part 4 (offline, L1): program copies over the save flags of file A. Which stored picture + list end gives usable flags with fewer stars, or works at several list ends?
Usable = key 2 or door bit (0xA0), moat bit (0x200), stars under 50 (N-07). The whole block 0x207700..0x20772F must be covered."""
from pc_lib import *
import glob
class RL:
    @staticmethod
    def stars(b):      # same as fast_lib.stars
        fl = int.from_bytes(b[8:12], "big"); return fl, sum(bin(b[12 + i] & 0x7F).count("1") for i in range(25)) + bin(fl >> 24 & 0x7F).count("1")
ROM = (ROOT / "roms/baserom.us.z64").read_bytes(); IM = bytearray(ROM[0xE7740 - 0x80:0xE7740 - 0x80 + 0x1000]); IM[0xEA0:] = bytes(0x160)      # the last 0x160 are live variables, not known here
def row_bytes(src, L, T, a, n):
    """bytes that the copy leaves at a..a+n, None if not covered"""
    r, k = shape(L); o = a - T
    if o < 0 or o + n > r * k: return None
    p = [(src & 0xFF8) + (o + i) & 0xFFF for i in range(n)]
    return None if max(p) >= 0xEA0 else bytes(IM[q] for q in p)
chk = row_bytes(0x1085, 0x843, 0x207398, 0x207700, 0x30); print("check console_run_3:", RL.stars(chk))
good = {}
for sh in range(0, 0xEA0 - 0x30, 8):
    f, s = RL.stars(bytes(IM[sh:sh + 0x30]))
    if f & 0xA0 and f & 0x200 and s < 50: good[sh] = (f, s)
print("shifts with usable flags", len(good), "stars", sorted((s, hex(f), hex(sh)) for sh, (f, s) in good.items())[:20])
ce = collections.Counter()
for v in cm_ends().values(): ce.update(v)
oth = collections.defaultdict(collections.Counter)
for g in glob.glob(str(ROOT / "runs/cs/hits.*.jsonl")) + glob.glob(str(ROOT / "runs/cv/hits*.jsonl")):
    for l in open(g):
        try: j = json.loads(l)
        except ValueError: continue
        for k, x in (j.get("other") or {}).items():
            if x and x[0]: oth[k][int(x[0], 16)] += 1
for k, c in oth.items(): print("ends", k, sum(c.values()), [(hex(a), n) for a, n in c.most_common(8)])
for src in ("ss", "fast", "rf"):
    e = np.load(D / f"ev.{src}.npy"); names = json.load(open(D / f"names.{src}.json")); T, s, L = (e[:, i].astype(np.int64) for i in (2, 3, 4)); t = (((L - 1) >> 12) + 1) * (((L - 1) & 0xFF8) + 8)
    w = np.nonzero((s >> 12 & 1 == 1) & (T <= 0x207700) & (T + t >= 0x207730))[0]; per = collections.defaultdict(dict); hist = collections.Counter()
    for i in w:
        sh = (int(s[i]) & 0xFF8) + 0x207700 - int(T[i]) & 0xFFF
        if sh in good: per[int(e[i, 0])][int(e[i, 1])] = (good[sh], int(T[i]), int(t[i])); hist[good[sh][1], hex(good[sh][0])] += 1
    print(src, "program copies over the flags", len(w), "usable", sum(hist.values()), "pictures", len(per), "by stars", sorted(hist.items())[:12])
    R = []
    for p, d in per.items():
        n = {k: sum(1 for E in d if E in c) for k, c in oth.items()}; R.append((sum(ce[E] for E in d), len(d), names[p] if not isinstance(names, dict) else p, min(v[0][1] for v in d.values()), n, [(hex(E), v[0][1], hex(v[1]), v[2]) for E, v in sorted(d.items())][:6]))
    for r in sorted(R, key=lambda r: (-r[0], -r[1]))[:8]: print("   ", r)
    print("   fewest stars:"); [print("   ", r) for r in sorted(R, key=lambda r: (r[3], -r[0]))[:5]]
