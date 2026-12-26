"""S-11, offline (no emulator): tests the pictures of ss_draw.py while they are drawn. Two audio buffers: rr (list ends near 0x1D5300) and ii8 (near 0x1D2100), one common RSP state each; every place is then tried with all known states.
    python scripts/ss_live.py <seconds> <threads> <name>      -> runs/ss/live.<name>.jsonl (narrow writes only), wide ones are counted"""
import collections, glob, json, random, sys, time, zlib
import ss_scan as SS
from ss_scan import L, O
import sh_lib as H
from sh_scan import merged
secs, th, name = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
t0, E, n, pos, say = time.time(), SS.evaluator(), collections.Counter(), {}, 0
S, X, _ = merged(); D = H.D
rr = sorted(S, key=S.get, reverse=True)[:60]
load = lambda p: E.load(p.read_bytes())
S8, X8, N8 = collections.Counter(), collections.Counter(), 0
for g in glob.glob(str(O / "j8.*.jsonl")) + glob.glob(str(O / "st8.*.jsonl")):
    for l in open(g):
        for a_, k_ in (z[:2] for z in json.loads(l)["s"]): X8[a_] += 1; S8[k_] += 1; N8 += 1
S8, X8 = {k: v / N8 for k, v in S8.items()}, {k: v / N8 for k, v in X8.items()}; i8 = sorted(S8, key=S8.get, reverse=True)[:80]
MORE = {"rr": {load(D / "jstates" / f"{k}.z"): k for k in rr[:30]}, "ii8": {load(O / "jstates" / f"{k}.z"): k for k in i8}}
MAIN = {b: list(m)[:3 if b == "ii8" else 2] for b, m in MORE.items()}; PX, PS = {"rr": X, "ii8": X8}, {"rr": S, "ii8": S8}
PAIRS, LIM = {}, 2.5e-4
for b in MORE:
    en = {e: p for e, p in PX[b].items() if (e > 0x1D4000) == (b == "rr")}
    PAIRS[b] = [(i, z) for i, k in MORE[b].items() if (z := sorted(e for e, p in en.items() if p * PS[b].get(k, 0) >= LIM))]
    print(b, "states", len(PAIRS[b]), "pairs", sum(len(z) for _, z in PAIRS[b]), "covered", round(sum(PS[b][MORE[b][i]] * en[e] for i, z in PAIRS[b] for e in z), 3), flush=True)
A, B = 160, 202
ENDS = {b: sorted(sorted(v, key=v.get, reverse=True)[:60]) for b, v in PX.items()}; ENDS["rr"] = [e for e in ENDS["rr"] if e > 0x1D4000]
out, seen = open(O / f"live.{name}.jsonl", "a"), set()
MIN = int(sys.argv[4]) if len(sys.argv) > 4 else 1200                            # first seed whose strips have lines 160 to 201
try: pos = {k: v for k, v in json.load(open(O / f"live.{name}.pos")).items()}
except FileNotFoundError: pass
def rows():
    for p in sorted(glob.glob(str(O / "strips.*.jsonl"))):
        if int(p.split(".")[-2]) < MIN: continue
        with open(p, "rb") as h, open(p.replace(".jsonl", ".bin"), "rb") as b:
            h.seek(pos.get(p, 0))
            for _ in range(256):
                l = h.readline()
                if not l.endswith(b"\n"): break
                pos[p] = pos.get(p, 0) + len(l); q = json.loads(l); b.seek(q[4]); f = zlib.decompress(b.read(q[5])); k = hash(f[2560:25600])
                if k in seen: n["same picture (other process)"] += 1; continue
                seen.add(k); yield p, q, bytes(640 * A) + f + bytes(L.FBN - 640 * B)
while time.time() - t0 < secs:
    v = list(rows())
    if not v: time.sleep(2); continue
    for a in range(0, len(v), 256):
        g = v[a:a + 256]; n["pictures"] += len(g)
        for band, ends in list(ENDS.items())[1:]:
            hs, tl = [], [0] * 4                                  # only pairs state x list end that are common enough to be steered to
            for s_, en in PAIRS[band]:
                h_, t_ = SS.cells(E, [s_], [x[2] for x in g], en, th); hs += h_; tl = [a_ + b_ for a_, b_ in zip(tl, t_)]
            n[band + " eval"] += tl[0]; n[band + " door pictures"] += tl[3]
            had, more, S, X = set(), MORE[band], PS[band], PX[band]
            for h in hs:
                if (h[1], h[2], h[6]) in had: continue
                had.add((h[1], h[2], h[6]))
                z = SS.verdict(h); p, q, fb = g[h[1]]
                if z["ptrs"]: n[band + " wide"] += 1; continue
                reset = int(z["count_reset"][1], 16) >> 24
                n[band + " narrow"] += 1; n[band + " NARROW, reset byte 0"] += not reset
                al, _ = SS.cells(E, list(more), [fb], [h[2]], th)
                st = [more[x[0]] for x in al if x[6] == h[6]]
                z.update(band=band, pic=q[0], r0=q[1], cam=q[2], P=q[3], tpl=q[6], file=p.replace("\\", "/").split("/")[-1], off=q[4], len=q[5], states=len(st), of=len(more), good=not reset, pend=X.get(h[2], 0), pstate=sum(S[s] for s in st), stl=st)
                out.write(json.dumps(z) + "\n"); out.flush()
                if not reset: print("PLACE", band, q[0], z["end"], z["write"], "dbg", z["dbg"], "states", f"{len(st)}/{len(more)}", "P(end) %.4f P(state) %.2f" % (z["pend"], z["pstate"]), "blocks", z["blocks"], z["other"], "stop", z["stop"], flush=True)
    json.dump(pos, open(O / f"live.{name}.pos", "w"))
    if time.time() - say > 60: say = time.time(); print(round(say - t0), dict(n), "near per place", SS.near(SS.hist(E)[0]), flush=True)
print("RESULT", dict(n), SS.near(SS.hist(E)[0]))
