"""S-18 test 8: address of a FULL handler entry = pixel pair (word 1 of the command) + pixel pair (segment table entry, chosen by the high byte of word 1). Census over the stored S-11 pictures and all list ends seen in cm:
how often is that sum in the 8 bytes from 0x32D578 (and 0x32D570), whatever the rest of the picture does?   python scripts/sv_t8.py <step>"""
import collections, glob, sys, time
from sv_lib import *
t0 = time.time(); step = int(sys.argv[1]); I0 = (np.arange(0x1D1A90, 0x1D23D0, 8) + 0x1fd808 - 0x3B5000) // 2; files = sorted(glob.glob(str(ROOT / "runs/ss/strips.1[23]*.jsonl"))) if len(sys.argv) > 2 else sorted(glob.glob(str(ROOT / "runs/ss/strips.13*.jsonl")))
n, tot, at, rows, bank, page, col = 0, 0, collections.Counter(), [], 0, collections.Counter(), collections.Counter()
for q, fb in strips(files, step):
    P = np.frombuffer(fb, ">u2").astype(np.uint32); n += 1; w0, p4, p6 = P[I0], P[I0 + 2], P[I0 + 3]; s = p4 >> 8; o = ((0xfa0 + 4 * s) & 0xfff) >> 1
    A = ((p4 << 16 | p6) + (P[I0 + o] << 16 | P[I0 + o + 1])) & 0xFFFFFF; tot += len(A); bank += int((A >> 16 == 0x32).sum())
    for a in A[(A >= 0x32D000) & (A < 0x32E000)].tolist(): page[a >> 8] += 1
    for k in np.nonzero((A >= 0x32D570) & (A < 0x32D580))[0]: at[hex(int(A[k]))] += 1; rows.append((q[0], int(I0[k]), hex(int(w0[k])), hex(int(p4[k])), hex(int(p6[k])), hex(int(P[I0[k] + o[k]])), hex(int(P[I0[k] + o[k] + 1]))))
print("pictures", n, "cells", tot, "bank 32", bank, "pages", sorted((hex(k), v) for k, v in page.items()), "at", at.most_common(), round(time.time() - t0)); print(len({r[0] for r in rows}), "pictures", rows[:25])
json.dump(rows, open(D / "t8.json", "w"))
