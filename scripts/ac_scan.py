"""S-09 step 2: offline, no emulator: every stored picture of S-01 x the sounds that the INTERPRETER build reaches (runs/ac/joint). Hits -> runs/ac/places.jsonl
    python scripts/ac_scan.py <seconds> <threads> [most states per kind 60] [blocks 500]
A sound state belongs to one audio list buffer, so it is only tried with list ends of that buffer. pot = sum of P(state) * P(list end | buffer)."""
import collections, glob, json, os, re, sys, time, zlib
os.environ["FAST_BLOCKS"] = sys.argv[4] if len(sys.argv) > 4 else "500"
import fast_lib as L
D = L.P.ROOT / "runs/ac"


def joint():
    """{kind: (P(state), {buffer: P(end)}, variants, {state: buffer})}; every variant counts the same"""
    S, X, N, B = collections.defaultdict(collections.Counter), collections.defaultdict(lambda: (collections.Counter(), collections.Counter())), collections.Counter(), {}
    for p in glob.glob(str(D / "joint/*.jsonl")):
        f = re.sub(r"\.\d+\.jsonl$", "", p.replace("\\", "/").split("/")[-1])
        for l in open(p):
            if l.endswith("\n"):
                s = json.loads(l)["s"]
                N[f] += 1
                for q in s:
                    S[f][q[1]] += 1 / len(s)
                    X[f][q[0] > 0x1D4000][q[0]] += 1 / len(s)
                    B[q[1]] = int(q[0] > 0x1D4000)
    return {f: ({k: v / N[f] for k, v in S[f].items()}, [{e: v / max(sum(X[f][b].values()), 1e-9) for e, v in X[f][b].items()} for b in (0, 1)], N[f], B) for f in N}


if __name__ == "__main__":
    secs, th, top = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 60
    t0, E = time.time(), L.Eval()
    E.ev.add(*L.P_first())
    J, PICS, seen = joint(), collections.defaultdict(list), set()
    for p in sorted(glob.glob("runs/fast/pics.*.jsonl")):
        with open(p, "rb") as h, open(p.replace(".jsonl", ".bin"), "rb") as b:
            for l in h:
                if l.endswith(b"\n"):
                    q = json.loads(l)
                    if q["fam"] in J and (q["pic"], q["fam"]) not in seen:
                        seen.add((q["pic"], q["fam"]))
                        b.seek(q["off"])
                        PICS[q["fam"]].append((q["pic"], b.read(q["len"])))
    done = set()
    if (D / "scan_done.json").exists():
        done = set(map(tuple, json.load(open(D / "scan_done.json"))))
    out, N, say = open(D / "places.jsonl", "a"), collections.Counter(), 0
    W = sorted(((v, f, k) for f, (S, X, n, B) in J.items() for k, v in S.items()), reverse=True)
    per = collections.Counter()
    print("kinds", {f: (len(PICS[f]), J[f][2], len(J[f][0]), [len(x) for x in J[f][1]]) for f in J}, "states to do", len(W), flush=True)
    for v, f, k in W:                                  # the most common state first
        per[f] += 1
        if (f, k) in done or per[f] > top or time.time() - t0 > secs:
            continue
        S, X, n, B = J[f]
        i = E.load((D / "jstates" / f"{k}.z").read_bytes())
        ends = sorted(e for e, x in X[B[k]].items() if x > 2e-4)
        for a in range(0, len(PICS[f]), 48):
            sub = PICS[f][a:a + 48]
            by = collections.defaultdict(list)
            for h in L.cells(E, [i], [zlib.decompress(x[1]) for x in sub], ends, th):
                by[h[1]].append(h)
            N["cells"] += len(sub) * len(ends)
            for j, hs in by.items():
                r = dict(pic=sub[j][0], fam=f, st=k, pst=v, pot=v * sum(X[B[k]][h[2]] for h in hs), hits=[[hex(h[2]), f"{h[7]:08x}", L.stars(h[5:])[1], h[4], round(X[B[k]][h[2]], 4)] for h in hs])
                N["places"] += 1
                out.write(json.dumps(r) + "\n")
                out.flush()
        E.d.fe_drop(i)
        done.add((f, k))
        json.dump(sorted(done), open(D / "scan_done.json", "w"))
        if time.time() - say > 30:
            say = time.time()
            print(round(say - t0), f, k, round(v, 4), dict(N), "states done", len(done), flush=True)
    print("RESULT", dict(N), "states", len(done), round(time.time() - t0), flush=True)
