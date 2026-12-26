"""Skeptic review of S-12: is ii8 an "exact" length? First difference between the plain and the exact (a=1) length reads, same input. Before the first difference the machines are the same, so that read is a pure test."""
import json
L = lambda n: json.load(open(f"runs/yr_review/{n}.json"))["ai"]["first"]
for a, b in (("t_len_rr", "t_len_rr_a1"), ("t_len_ii", "t_len_ii_a1"), ("t_len_ii8", "t_len_ii8_a3")):
    x, y = L(a), L(b); d = [i for i, (p, q) in enumerate(zip(x, y)) if p != q]
    print(a, b, "reads", len(x), "differ", len(d), "first at read", d[0] if d else None, (x[d[0]], y[d[0]]) if d else "")
