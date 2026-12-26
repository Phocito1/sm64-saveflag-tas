"""S-18 test 9: census of the state-free path 'SAVEBUFF with a (0,1,x) count pixel' = 72 bytes from the picture to pixel pair + pixel pair, and of its single conditions. Stored S-11 pictures, all cm list ends.  python scripts/sv_t9.py <step>"""
import collections, glob, sys, time
from sv_lib import *
t0 = time.time(); step = int(sys.argv[1]); I0 = (np.arange(0x1D1A90, 0x1D23D0, 8) + 0x1fd808 - 0x3B5000) // 2; files = sorted(glob.glob(str(ROOT / "runs/ss/strips.13*.jsonl"))); c = collections.Counter(); H = np.zeros(65536); NB = collections.Counter(); hc = collections.Counter(); cnt = collections.Counter(); ex = []
for q, fb in strips(files, step):
    P = np.frombuffer(fb, ">u2").astype(np.int64); c["pictures"] += 1; H += np.bincount(P[320 * 160:320 * 202], minlength=65536)
    w0, p4, p6 = P[I0], P[I0 + 2], P[I0 + 3]; op = w0 >> 8 & 127; h = P[I0 + (0xc90 >> 1) + op] & 0xffc; s = p4 >> 8; o = ((0xfa0 + 4 * s) & 0xfff) >> 1; A = ((p4 << 16 | p6) + (P[I0 + o] << 16 | P[I0 + o + 1])) & 0xFFFFFF; cp, pp = P[I0 + 0x7f2], P[I0 + 0x7f1]
    sb, c72 = (h == 0x254) | (h == 0x250), (cp >= 0x41) & (cp <= 0x47); d = ((pp & 0xff8) - 0x380 & 0xfff) >> 1; b4, b12, b20 = (P[I0 + ((d + k) & 0x7ff)] >> 8 for k in (2, 6, 10)); fit = (b4 == 0) & (b12 == 0) & (b20 > 0)
    c["cells"] += len(I0); c["savebuff"] += int(sb.sum()); c["count 72"] += int(c72.sum()); c["both"] += int((sb & c72).sum()); c["fit"] += int(fit.sum()); c["savebuff & 72 & fit"] += int((sb & c72 & fit).sum()); c["72 & fit"] += int((c72 & fit).sum()); c["bank 32"] += int((A >> 16 == 0x32).sum()); c["A D5"] += int((A >> 8 == 0x32D5).sum()); c["A 570"] += int((A & ~7 == 0x32D570).sum()); c["A 578"] += int((A & ~7 == 0x32D578).sum()); c["all three, bank 32"] += int((sb & c72 & fit & (A >> 16 == 0x32)).sum())
    for v in cp[sb].tolist(): cnt[v] += 1
    for v in h.tolist(): hc[v] += 1
print(dict(c), round(time.time() - t0)); n = c["cells"]; print({k: f"{v / n:.2e}" for k, v in c.items()})
print("handlers", [(f"{k:03x}", round(v / n, 4)) for k, v in hc.most_common(60)]); print({f"{k:03x}": v / n for k, v in hc.items() if k in (0x470, 0x474, 0x478, 0x47c, 0x480, 0x484, 0x488, 0x48c, 0x490, 0x494, 0x498, 0x49c, 0x87c, 0x880, 0x884, 0x250, 0x254)})
f = H / H.sum(); np.save(D / "hist.npy", f); nz = np.nonzero(f)[0]; S = np.zeros(65536)
for a in nz: S[(a + nz) & 0xffff] += f[a] * f[nz]
print("sum of two independent pixels: D578-F %.2e D570-7 %.2e D560-F %.2e D5xx %.2e" % (S[0xD578:0xD580].sum(), S[0xD570:0xD578].sum(), S[0xD560:0xD570].sum(), S[0xD500:0xD600].sum()), "low byte 32 after sum %.3f" % sum(S[(k << 8) | 0x32] for k in range(256)))
B = collections.Counter()
for a in nz:
    for b in nz:
        if 0xD578 <= (a + b & 0xffff) < 0xD580: B[f"{min(a, b):04x}+{max(a, b):04x}"] += f[a] * f[b]
print("pairs for D578", [(k, tuple(((int(x, 16) >> 11, int(x, 16) >> 6 & 31, int(x, 16) >> 1 & 31, int(x, 16) & 1)) for x in k.split("+")), f"{v:.1e}") for k, v in B.most_common(16)])
