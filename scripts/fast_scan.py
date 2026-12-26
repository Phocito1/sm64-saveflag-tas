"""S-01: offline (no emulator): every saved picture x every sound that late patterns can reach on its kind of plan (runs/fast/joint, jstates). Key hits -> runs/fast/places.jsonl
    python scripts/fast_scan.py <seconds> <threads>
pot = expected key hits per late pattern on a random variant = sum of P(state) * P(list end)."""
import collections
import glob
import json
import sys
import time
import zlib
import fast_lib as L

secs, th = float(sys.argv[1]), int(sys.argv[2])
D, t0, E = L.P.ROOT / "runs/fast", time.time(), L.Eval()
E.ev.add(*L.P_first())
PICS, seen, pos, ids, done, N = collections.defaultdict(list), set(), {}, {}, collections.defaultdict(int), collections.Counter()
out = open(D / "places.jsonl", "a")
say = 0
while time.time() - t0 < secs:
    J, B, busy = L.joint(), L.buffers(), False
    for p in glob.glob(str(D / "pics.*.jsonl")):
        with open(p, "rb") as h, open(p.replace(".jsonl", ".bin"), "rb") as b:
            h.seek(pos.get(p, 0))
            for l in h:
                if not l.endswith(b"\n"):
                    break
                pos[p] = pos.get(p, 0) + len(l)
                q = json.loads(l)
                if (q["pic"], q["fam"]) not in seen:
                    seen.add((q["pic"], q["fam"]))
                    b.seek(q["off"])
                    PICS[q["fam"]].append((q["pic"], b.read(q["len"])))
    for fam, v in PICS.items():
        if fam not in J:
            continue
        S, X, _ = J[fam]
        ks = []
        for k in sorted(S, key=S.get, reverse=True)[:500]:
            if k not in ids:
                try:
                    ids[k] = E.load((D / "jstates" / f"{k}.z").read_bytes())
                except Exception:
                    continue
            ks.append(k)
        ends = sorted(X)
        for a in range(0, len(v), 24):
            new = [k for k in ks if done[fam, k] < min(a + 24, len(v)) and done[fam, k] <= a + 23]
            part = [(j, x) for j, x in enumerate(v[a:a + 24], a)]
            groups = collections.defaultdict(list)
            for k in new:
                groups[max(done[fam, k], a)].append(k)
            for (lo, buf), g in [((lo, x), [k for k in g if x in B[k]]) for lo, g in groups.items() for x in (0, 1)]:
                sub, ends = v[lo:a + 24], sorted(e for e in X if (e > 0x1D4000) == buf)
                if not g or not ends:
                    continue
                hits = L.cells(E, [ids[k] for k in g], [zlib.decompress(x[1]) for x in sub], ends, th)
                N["cells"] += len(g) * len(sub) * len(ends)
                N["mass"] += sum(S[k] for k in g) * len(sub)
                name, by = {ids[k]: k for k in g}, collections.defaultdict(list)
                for h in hits:
                    by[h[1]].append(h)
                for j, hs in by.items():
                    pot = sum(S[name[h[0]]] * X[h[2]] for h in hs) / sum(X[e] for e in ends) * sum(X.values())
                    N["places"] += 1
                    r = dict(picture=sub[j][0], fam=fam, pot=pot, hits=[[hex(h[2]), name[h[0]], f"{h[7]:08x}", L.stars(h[5:])[1], h[4], round(S[name[h[0]]], 3), round(X[h[2]], 3)] for h in hs])
                    out.write(json.dumps(r) + "\n")
                    out.flush()
                    print("PLACE", json.dumps(r)[:400], flush=True)
            for k in new:
                done[fam, k] = min(a + 24, len(v))
            busy |= bool(new)
    if time.time() - say > 60:
        say = time.time()
        print(round(say - t0), "pictures", len(seen), dict(N), "kinds", {f: (len(PICS[f]), J[f][2], len(J[f][0]), len(J[f][1])) for f in PICS if f in J}, flush=True)
    if not busy:
        time.sleep(3)
print("RESULT", len(seen), dict(N), flush=True)
