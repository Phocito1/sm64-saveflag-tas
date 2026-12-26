"""S-06, offline: every saved picture of the short setup x the list ends and RSP states that late patterns reach (runs/sh/joint, jstates). Key hits -> runs/sh/places.jsonl
    python scripts/sh_scan.py <seconds> <threads> [most states 160] [skip the first n]
All kinds of plan are treated as one. pot = expected key hits per late pattern = sum of P(state) * P(list end).
A reported hit changes the flags with bit 0x80 or 0x20 and writes at most 64 blocks of 8 bytes, so no spray."""
import collections
import glob
import json
import sys
import time
import zlib
import sh_lib as H
from sh_lib import L, D

secs, th, top = (float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 160) if __name__ == "__main__" else (0, 0, 0)
skip = int(sys.argv[4]) if __name__ == "__main__" and len(sys.argv) > 4 else 0
t0, FN = time.time(), L.FBN
seen, pics, pos, ids, done, N, say = set(), [], {}, {}, collections.defaultdict(int), collections.Counter(), 0



def picture(p, q):
    with open(p.replace(".jsonl", ".bin"), "rb") as b:
        b.seek(q["off"])
        z = zlib.decompress(b.read(q["len"]))
    if "strip" in q:
        a, e = q["strip"]
        z = bytes(640 * a) + z + bytes(FN - 640 * e)
    return z


def merged():
    S, X, t = collections.Counter(), collections.Counter(), 0
    for s, x, n in H.joint().values():
        t += n
        for k, v in s.items():
            S[k] += v * n
        for k, v in x.items():
            X[k] += v * n
    return {k: v / t for k, v in S.items()}, {k: v / t for k, v in X.items()}, t


if __name__ == "__main__":
    out, E = open(D / "places.jsonl", "a"), L.Eval()
    E.ev.add(*L.P_first())
    while time.time() - t0 < secs:
        S, X, nv = merged()
        for p in glob.glob(str(D / "pics.*.jsonl")):
            with open(p, "rb") as h:
                h.seek(pos.get(p, 0))
                for l in h:
                    if not l.endswith(b"\n"):
                        break
                    pos[p] = pos.get(p, 0) + len(l)
                    q = json.loads(l)
                    if q["pic"] not in seen:
                        seen.add(q["pic"])
                        pics.append((q["pic"], p, q))
        ks = []
        for k in sorted(S, key=S.get, reverse=True)[skip:top]:
            if k not in ids:
                try:
                    ids[k] = E.load((D / "jstates" / f"{k}.z").read_bytes())
                except Exception:
                    continue
            ks.append(k)
        ends, busy = list(range(0x1D50A8, 0x1D5528, 8)), False
        for a in range(0, len(pics), 24):
            part = pics[a:a + 24]
            g = collections.defaultdict(list)
            for k in ks:
                if done[k] < a + len(part) and done[k] >= a:
                    g[done[k]].append(k)
            for lo, ks2 in g.items():
                busy = True
                sub = pics[lo:a + len(part)]
                hits = L.cells(E, [ids[k] for k in ks2], [picture(p, q) for _, p, q in sub], ends, th)
                N["cells"] += len(ks2) * len(sub) * len(ends)
                name, by = {ids[k]: k for k in ks2}, collections.defaultdict(list)
                for h in hits:
                    by[h[1]].append(h)
                for j, hs in by.items():
                    r = dict(picture=sub[j][0], pot=sum(S[name[h[0]]] * X.get(h[2], 3e-4) for h in hs),
                             hits=[[hex(h[2]), name[h[0]], f"{h[7]:08x}", L.stars(h[5:])[1], h[4], round(S[name[h[0]]], 4), round(X.get(h[2], 3e-4), 4)] for h in hs])
                    N["places"] += 1
                    out.write(json.dumps(r) + "\n")
                    out.flush()
                    print("PLACE", json.dumps(r)[:360], flush=True)
                for k in ks2:
                    done[k] = a + len(part)
        if time.time() - say > 60:
            say = time.time()
            print(round(say - t0), "pictures", len(pics), "variants", nv, "states", len(ks), "ends", len(ends), dict(N), flush=True)
        if not busy:
            time.sleep(3)
    print("RESULT", len(pics), dict(N), flush=True)
