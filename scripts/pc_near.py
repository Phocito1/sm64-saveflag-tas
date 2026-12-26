"""S-20 step 2: what the copies of the stored pictures would do. python scripts/pc_near.py <source ...>
Uses the chip program image from ROM (offset 0xE7740 = IMEM 0x1080) for sources with bit 12."""
from pc_lib import *
rom = (ROOT / "roms/baserom.us.z64").read_bytes(); IM = np.frombuffer(rom[0xE7740 - 0x80:0xE7740 - 0x80 + 0x1000], "u1")
CM = cm_ends(); ce = collections.Counter()
for s, c in CM.items():
    if s.startswith("cm"): ce.update(c)
tot = sum(ce.values()); print("cm end records", tot, "different", len(ce), "top", [(hex(e), v) for e, v in ce.most_common(12)], {s: sum(c.values()) for s, c in CM.items()})
for src in sys.argv[1:]:
    e = np.load(D / f"ev.{src}.npy"); N = json.load(open(D / f"names.{src}.json")); H = np.load(D / f"hist.{src}.npy"); print("==", src, "pictures", len(N), "copies", len(e), "of rows", int(H.sum()))
    E, T, s, L = (e[:, i].astype(np.int64) for i in (1, 2, 3, 4)); tot_ = (((L - 1) >> 12) + 1) * (((L - 1) & 0xFF8) + 8)
    print("source is program", round(float((s >> 12 & 1).mean()), 3), "length halfword red 0/1/2:", [round(float(((L >> 11) == r).mean()), 4) for r in (0, 1, 2)], "bytes <= 0x60:", round(float((tot_ <= 0x60).mean()), 5))
    DB = 0x32D58C; cov = (T <= DB) & (T + tot_ > DB); print("copies that cover the debug byte", int(cov.sum()), "different (picture-free) writes", len({tuple(x) for x in e[cov][:, 2:5]}))
    v = np.where(s >> 12 & 1, IM[(s + DB - T) & 0xFFF], 1); aud = (T <= 0x32D57C); a = np.where(aud, IM[(s + 0x32D57C - T) & 0xFFF], 1)
    for nm, w in (("starts 0x588", cov & (T == 0x32D588)), ("starts 0x580", cov & (T == 0x32D580)), ("0x578", cov & (T == 0x32D578)), ("0x570", cov & (T == 0x32D570)), ("0x560/8", cov & (T >= 0x32D560) & (T < 0x32D570)), ("lower", cov & (T < 0x32D560))):
        print("  ", nm, int(w.sum()), "short (<= 0x60 past)", int((w & (T + tot_ <= 0x32D5D8)).sum()))
    near = (T >= 0x32D588 - 0x40000) & (T < 0x32D588 + 0x40000); print("copies aimed within 0x40000 of the debug byte", int(near.sum()), "short ones", int((near & (tot_ <= 0x60)).sum()))
    good = cov & (T >= 0x32D568) & (T + tot_ <= 0x32D5D8)
    for i in np.nonzero(good)[0][:40]: print("   GOOD", N[e[i, 0]][:4], [hex(x) for x in e[i, 1:]], "end count in cm", ce.get(int(E[i]), 0))
    print("  rest covering:", [([hex(x) for x in e[i, 1:5]], int(tot_[i]), ce.get(int(E[i]), 0)) for i in np.nonzero(cov & ~good)[0][:12]])
    tt = collections.Counter((T[near] - 0x32D588).tolist()); print("  nearest targets", sorted(tt.items(), key=lambda x: abs(x[0]))[:16])
