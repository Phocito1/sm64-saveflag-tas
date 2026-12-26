"""S-20: how often do real copies (all stored pictures, all list ends) reach the other places that lead to "The End" or the stage select? list.t = all different program copies over them.
Also: which low halves of a target can two picture pixels make at all (sum of two sampled pixels)?"""
from pc_lib import *
import n64
S = n64.symbols(); A = lambda s: S[s] & 0xFFFFFF; nm = {a & 0xFFFFFF: s for s, a in S.items()}
P = {"eval_script_op": (0x37E1A0, 0x37E2C4), "script +1B0..1EF": (0x7E3B0, 0x7E3F0), "debug byte": (0x32D58F, 0x32D590), "initiate_delayed_warp": (0x24AEDC, 0x24B13C), "warp_special": (0x24978C, 0x2497B8), "play_mode_change_level": (0x24B880, 0x24B9B8), "init_level": (0x24BA8C, 0x24BCD8)}
F = {"segment table": (0x33B400, 0x33B480), "level script vars 38BE20": (0x38BE20, 0x38BE40), "ending of level_update data 33B240": (0x33B240, 0x33B270), "D_80339EE0": (0x339EE0, 0x339EE2)}; P.update(F)
print("check of the addresses", {hex(a): nm.get(a) for a in (0x37E1A0, 0x24AEDC, 0x24978C, 0x24B880, 0x24BA8C, 0x33B400)})
out = collections.Counter()
for src in ("ss", "fast", "rf"):
    e = np.load(D / f"ev.{src}.npy"); T, s, L = (e[:, i].astype(np.int64) for i in (2, 3, 4)); t = (((L - 1) >> 12) + 1) * (((L - 1) & 0xFF8) + 8); im = s >> 12 & 1 == 1
    for k, (a, b) in P.items():
        w = (T < b) & (T + t > a); small = w & (t <= 256)
        u, c = np.unique(np.stack([T[w & im], s[w & im] & 0x1FF8, ((L[w & im] - 1) & 0xFFF8) + 1], 1), axis=0, return_counts=True)
        print(src, k, "copies", int(w.sum()), "of the program", int((w & im).sum()), "different", len(u), "up to 256 bytes", int(small.sum()), "of the program", int((small & im).sum()))
        if k not in ("debug byte", "init_level"):
            for x, y in zip(u.tolist(), c.tolist()): out[tuple(x)] += y
L = [list(x) for x, _ in out.most_common()]; json.dump(L, open(D / "list.t.json", "w")); print("list.t", len(L))
