"""S-12: play a drawn place with real input (recompiler console, real pictures) and test the real picture offline.  python scripts/rf_real.py <pic,pic,..> <variants>   -> rows with the real picture go to runs/rf/cams.1.jsonl"""
import collections, glob, json, os, random, sys, zlib
os.environ["FAST_BLOCKS"] = "500"
import fast_lib as L
import rf_render as Q
from fast_plans import first
D = L.P.ROOT / "runs/rf"
famof = lambda q: "_".join(map(str, (first(q)[1], q["p"], q["yaw1"], q["yaw2"], round(q["v"], -4))))
PL = collections.defaultdict(list)
for p in glob.glob("runs/fast/plans.*.jsonl"):
    for l in open(p):
        for q in json.loads(l)["plans"]: PL[famof(q)].append(q)
R = [json.loads(l) for g in glob.glob(str(D / "fplaces.*.jsonl")) for l in open(g) if l.endswith("\n")]
w, E, rng = L.World(), L.Eval(), random.Random(1); E.ev.add(*L.P_first())
have = {json.loads(l)["pic"] for l in open(D / "cams.1.jsonl")} if (D / "cams.1.jsonl").exists() else set()
for r in R:
    if sys.argv[1] != "all" and r["pic"] not in sys.argv[1].split(","): continue
    draw = zlib.decompress(bytes.fromhex(r["fb"])); ids = {}
    for h in r["hits"]: ids.setdefault(h[1], None)
    ids = {E.load((D / "jstates" / f"{k}.z").read_bytes()): k for k in list(ids)[:6]}; ends = list(range(0x1D1C00, 0x1D2400, 8))
    c = collections.Counter()
    for i in range(int(sys.argv[2])):
        pl = dict(rng.choice(PL[r["fam"]])); pl["signs"] = {int(k): v for k, v in pl["signs"].items()}
        kick = 0 if pl["xs"][1] <= -79900 else 1
        x = w.make(pl, r["r0"], kick, {int(k): v for k, v in r["cam"].items()})
        if not x: c["missed"] += 1; continue
        a = w.play(x[1], x[0], cap=1)
        if not a: c["no derail"] += 1; continue
        a_, b_ = a["fb"][640 * Q.ROW0:640 * Q.ROW1], draw[640 * Q.ROW0:640 * Q.ROW1]
        diff = sum(u != v for u, v in zip(a_[::2], b_[::2])) / (len(a_) // 2)
        hs = sorted({(hex(h[2]), f"{h[7]:08x}", L.stars(h[5:])[1]) for h in L.cells(E, list(ids), [a["fb"]], ends, 4)})
        c[a["pic"], round(diff, 3), str(hs)] += 1
        if any(int(h[1], 16) & 0xA0 and h[2] < 50 for h in hs) and a["pic"] not in have:
            have.add(a["pic"]); open(D / "cams.1.jsonl", "a").write(json.dumps(dict(pic=a["pic"], fam=r["fam"], r0=r["r0"], cam=r["cam"], drawn=r["pic"], ends=hs, fb=zlib.compress(a["fb"], 9).hex())) + "\n")
    print(r["pic"], "drawn; real:", c.most_common(5), flush=True)
