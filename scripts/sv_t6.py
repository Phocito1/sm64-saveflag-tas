"""S-18 test 6: registers of the RSP states at the list-end read (cm), and fixed DMEM after the read. Which registers RESAMPLE uses when it is entered in the middle: 2-7 table/in pointers, 8-17, 18 count, 19 out pointer, 20/21 temp pointers, 23 tmpData, 24 audio struct."""
import collections, sys, struct
from sv_lib import *
import ctypes as C
E = evaluator(); S, X, J = cmsounds(); tot = sum(S.values())
print("state  share | r1..r31");
for k, c in S.most_common(int(sys.argv[1]) if len(sys.argv) > 1 else 45):
    i = state(E, k); a, v = (C.c_uint32 * 32)(), (C.c_int16 * 256)(); E.d.pe_regs(i, a, v); a = list(a)
    s16 = lambda x: ((x & 0xFFFF) ^ 0x8000) - 0x8000
    print(k[:6], f"{c/tot:.3f}", "cnt18", a[18] if a[18] < 1 << 31 else a[18] - (1 << 32), "out19 %x" % (a[19] & 0xFFFF), "r17 %x r9 %x r13 %x r5 %x r16 %x r8 %x r12 %x r4 %x r15 %x r7 %x r11 %x r3 %x r14 %x r6 %x r10 %x r2 %x" % tuple(a[q] & 0xFFFF for q in (17, 9, 13, 5, 16, 8, 12, 4, 15, 7, 11, 3, 14, 6, 10, 2)), "r20 %x r21 %x r23 %x r24 %x r31 %x" % tuple(a[q] & 0xFFFFF for q in (20, 21, 23, 24, 31)), "v18", [v[18 * 8 + q] for q in range(8)], "v31", v[31 * 8], "v22", v[22 * 8 + 7], "v23", [v[23 * 8], v[23 * 8 + 7]])
