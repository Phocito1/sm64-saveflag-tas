"""S-18 test 2: which pixels feed the write? Takes tasks of the console model with one 32-byte write in 0x300000-0x34FFFF, swaps every pixel in turn (one brightness step; black) and lists what moves address, bytes 4, 12, 20."""
import collections, sys, time, random
from sv_lib import *
E = evaluator(); S, X, J = cmsounds(); P = rfpics(); names = sorted(P); rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
want = int(sys.argv[2]) if len(sys.argv) > 2 else 5
cells = list(J); wt = [J[k] for k in cells]; ids = {}; got = 0; F0 = 320 * 160
def rng_rows(ch): return sorted({160 + int(k) // 320 for k in ch})
while got < want:
    k, e = rng.choices(cells, wt)[0]
    if k not in ids: ids[k] = state(E, k)
    nm = rng.choice(names); fb = P[nm][0]; w = task(E, ids[k], fb, e)
    if len(w) != 1 or w[0][1] != 32 or w[0][2] or not 0x100000 <= w[0][0] < 0x380000: continue
    got += 1; R0 = e + 0x1fd808 - 0x3B5000; print("==", nm, k, hex(e), "row at", R0 // 2 // 320, R0 // 2 % 320, "write", hex(w[0][0]), w[0][5].hex(" ", 4))
    b = np.frombuffer(w[0][5], ">u4"); A0 = w[0][0]
    for val, name in ((-0x0842, "one step"), (1, "black")):
        s = sens(E, ids[k], fb, e, 0, F0, F0 + 320 * 40, val)
        gone = np.nonzero((s[:, 0] != A0) & ((s[:, 1] != 32)))[0]; addr = np.nonzero((s[:, 0] != A0) & (s[:, 1] == 32))[0]
        same = s[:, 1] == 32; by = {}
        for name2, wd, sh in (("b4", 1, 24), ("b12", 3, 24), ("b20", 5, 24)): by[name2] = np.nonzero(same & ((s[:, 2 + wd] >> sh) != (int(b[wd]) >> sh)))[0]
        words = [int((same & (s[:, 2 + q] != b[q])).sum()) for q in range(8)]
        rel = lambda v: [int(2 * (F0 + x) - R0) for x in v]
        print(f"  {name}: no write or other shape {len(gone)} at", [hex(x) for x in rel(gone)][:24], "| address", len(addr), [(hex(x), hex(int(s[q, 0]) - A0)) for x, q in zip(rel(addr), addr)][:14])
        for q, v in by.items(): print("     ", q, len(v), [(hex(x), int(s[z, 2 + int(q[1:]) // 4]) >> 24) for x, z in zip(rel(v), v)][:20])
        print("      words changed by", words)
