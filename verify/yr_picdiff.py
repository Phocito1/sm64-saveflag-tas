exec(open("verify/yr_endpic.py").read().split("P = ")[0])
P = "runs/yr_review/pic/"
for a, b in (("s12_rf3_ii8_a_end", "s12_rf3_ii8_b_end"), ("s12_rf3_ii8_a_lvl6_5990", "s12_rf3_ii8_b_lvl6_5990"), ("s11_end1_rr_a_grandstar", "s11_end1_rr_b_grandstar"), ("s12_rf4_rr_a_lvl21_7677", "s12_rf4_rr_b_lvl21_7677")):
    x, y = rd(P + a + ".png"), rd(P + b + ".png"); n = sum(u != v for r, s in zip(x[2], y[2]) for u, v in zip(r, s)); m = max((abs(u - v) for r, s in zip(x[2], y[2]) for u, v in zip(r, s)), default=0)
    print(a, "bytes different", n, "of", x[0] * x[1] * 3, "largest", m)
