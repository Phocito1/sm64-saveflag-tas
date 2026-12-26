"""S-09 step 1: reads of the audio length register at the same emulated instant, our setting against the same setting with up to date reads (knob a=1), until the two runs part.  python scripts/ac_same.py <pkl rr> <pkl rr:a=1>"""
import pickle, sys
A, B = ([x for x in pickle.load(open(p, "rb"))["ev"] if x[0] in (4, 5)] for p in sys.argv[1:3])
n = same = 0; d = []
for x, y in zip(A, B):
    if x[1] != y[1]:
        break
    if x[0] == 5:
        n += 1
        if x[2] != y[2]:
            d.append((n, x[1], x[2], y[2], x[-1]))
print("length reads at equal times before the runs part", n, "different", len(d), "(number, time, our setting, up to date, video frame block)", d[:12])
print("runs part at event", x, y)
