"""S-18 test 5 (reads runs/sv/ev4.npy): per entry address: share of black bytes 4, 12, 20, how the address spreads, and whether it is a raw pixel pair."""
import collections, sys
from sv_lib import *
R = np.load(D / "ev4.npy"); z = R[(R[:, 4] == 32) & (R[:, 5] == 0)]; U = np.unique(z[:, [3, 8, 2] + list(range(9, 17))], axis=0); print(len(U))
en = U[:, 1]; b4, b12, b20 = U[:, 4] >> 24, U[:, 6] >> 24, U[:, 8] >> 24
for e, c in collections.Counter(en.tolist()).most_common(24):
    q = en == e; a = U[q, 0]; print(f"{e:03x}", c, "b4=0 %.3f b12=0 %.3f both %.4f b20=0|both %s" % ((b4[q] == 0).mean(), (b12[q] == 0).mean(), ((b4[q] == 0) & (b12[q] == 0)).mean(), (b20[q & (b4 == 0) & (b12 == 0)] == 0).mean() if (q & (b4 == 0) & (b12 == 0)).any() else None), "banks", {hex(k)[2:]: v for k, v in sorted(collections.Counter((a >> 16).tolist()).items())} if c > 600 else "", "w2", collections.Counter(hex(x) for x in U[q, 5].tolist()).most_common(3))
