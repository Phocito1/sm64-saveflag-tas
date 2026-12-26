"""Skeptic review of S-09, read only: audio length reads in the track's recordings (runs/ac/cap_B_*.pkl). How many have bit 2 set? include/PR/rcp.h:617 says of the register "Bottom 3 bits are ignored"."""
import pickle
for s in ("rr", "rra1", "ri", "ir", "ii"):
    r = [x[2] for x in pickle.load(open(f"runs/ac/cap_B_{s}.pkl", "rb"))["ev"] if x[0] == 5]
    print(s, "length reads", len(r), "first", r[:8], "not a multiple of 8:", sum(v % 8 != 0 for v in r))
