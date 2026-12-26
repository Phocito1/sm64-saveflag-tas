"""S-12: odds of pictures in one setting from the recorded sounds (runs/rf/joint).  python scripts/rf_odds.py <head> <setting> <picture,..> [kind]
Prints which recorded states can hit, at which ends, and P(state), P(end), expected hits per 1000 sounds."""
import collections, glob, json, os, sys, zlib
os.environ.setdefault("FAST_BLOCKS", "500")
import fast_lib as L
D = L.P.ROOT / "runs/rf"
head, setting, pics = sys.argv[1], sys.argv[2], sys.argv[3].split(",")


def joint(head, setting, fam):
    S, X, n, B = collections.Counter(), [collections.Counter(), collections.Counter()], 0, {}
    for g in glob.glob(str(D / f"joint/{head}.{setting}.{fam}.*.jsonl")):
        for l in open(g):
            if l.endswith("\n"):
                s = json.loads(l)["s"]; n += 1
                for e, k, _ in s:
                    S[k] += 1 / len(s); X[e > 0x1D4000][e] += 1 / len(s); B[k] = int(e > 0x1D4000)
    return S, X, n, B


if __name__ == "__main__":
    E = L.Eval(); E.ev.add(*L.P_first())
    for pic in pics:
        fb = None
        for g in glob.glob("runs/fast/pics.*.jsonl"):
            for l in open(g):
                if l[9:17] == pic:
                    q = json.loads(l); fam = q["fam"]
                    with open(g.replace(".jsonl", ".bin"), "rb") as b: b.seek(q["off"]); fb = zlib.decompress(b.read(q["len"]))
            if fb: break
        S, X, n, B = joint(head, setting, fam)
        tot, m = 0, sum(S.values())
        print(pic, fam, "variants", n, "states", len(S), "ends", [len(x) for x in X])
        for k, v in S.most_common(400):
            i = E.load((D / "jstates" / f"{k}.z").read_bytes()); b = B[k]
            xs = X[b]; t = sum(xs.values())
            hs = L.cells(E, [i], [fb], list(range(0x1D1C00, 0x1D2400, 8)) if not b else list(range(0x1D4F00, 0x1D5900, 8)), 2)
            E.d.fe_drop(i)
            for h in hs:
                p = v / m * sum(xs.get(h[2] + d, 0) for d in (-8, 0, 8)) / 3 / t
                tot += p; print("  ", k[:4], round(v / m, 4), hex(h[2]), f"{h[7]:08x}", L.stars(h[5:])[1], "blocks", h[4], "P(end) smoothed", round(p / (v / m), 5))
        print("   expected hits per 1000 sounds", round(1000 * tot, 4))
