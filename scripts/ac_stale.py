"""S-09 step 1: how old are the audio length values the game gets? consumed bytes = all bytes queued - value read; the chip eats 4 bytes per period, so (consumed / 4) * period - time is constant for an up to date chip.
    python scripts/ac_stale.py <pkl> ..."""
import pickle, sys, collections
import numpy as np
for p in sys.argv[1:]:
    ev = sorted((x for x in pickle.load(open(p, "rb"))["ev"] if x[0] in (4, 5)), key=lambda x: x[1])
    tot, T, N = 0, [], []
    for x in ev:
        if x[0] == 4:
            tot += x[3]
        elif x[3] == 1:
            T.append(x[1]); N.append((tot - x[2]) // 4)
    T, N = np.array(T[3000:], float), np.array(N[3000:], float)        # VCUtM part: no more pauses of the chip
    j = np.concatenate([[0], np.nonzero(np.diff(N) > 2000)[0] + 1])
    a, b = np.polyfit(N, T, 1)
    per = 187500000 / round(187500000 / a) if 0 else a
    r = (T - per * N) / per                                              # age of the value in samples, up to a constant
    r -= np.percentile(r, 0.5)
    print(p, "reads", len(T), "period (clocks)", round(a, 4), "spread of age in samples: 1%, 50%, 99%, max", [round(float(np.percentile(r, q)), 2) for q in (1, 50, 99, 100)], "older than one sample", int((r > 1.02).sum()))
