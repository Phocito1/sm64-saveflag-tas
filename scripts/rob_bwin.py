"""S-03 step 4b: places (picture, list end, sound state) that write to the save block for BizHawk's Ares64.
There the derail comes one audio frame later than in our build (runs/rob/trace*_bhr.log): list ends 0x1D2000..0x1D2480, and often already the NEXT picture. Pictures come from our build. SEARCH ONLY (states).
    python scripts/rob_bwin.py bank <out.jsonl>                              pictures already recorded in runs/pair/*/*.pkl
    python scripts/rob_bwin.py farm <out.jsonl> <seconds> <part> <of> [skip]        pictures of runs/pair/farm.*.jsonl, made again from their tails"""
import collections
import glob
import hashlib
import json
import sys
import time
import pair_lib as P
P.DLL = "external/pair/pair_eval2.dll"
B = (0x1D2000, 0x1D2480) if sys.argv[1] != "wide" else None
ev = P.Eval()
ids = [P.Rec(ev, P.ROOT / q["path"]).id for q in json.load(open(P.ROOT / "runs/pair/states.json"))]
ev.d.pe_limit(30000)
mode, out, t0 = sys.argv[1], sys.argv[2], time.time()


def look(name, fbs, tails, info):
    hits, t = [], [0]
    for w in [B] if B else [(0x1D1C00, 0x1D2600), (0x1D4C00, 0x1D5A00)]:
        h, u = ev.ends(ids, fbs, *w, threads=3, most=5000)
        hits, t = hits + h, [t[0] + u[0]]
    pl = collections.defaultdict(set)
    for s, p, e, ad, l, why, k in hits:
        pl[p, e, ad, l, k].add(ids.index(s))
    for (p, e, ad, l, k), v in sorted(pl.items()):
        r = dict(pic=info[p], end=hex(e), address=hex(ad), bytes=l, rows=k, states=sorted(v), tail=tails[p])
        print("PLACE", r["pic"], r["end"], r["address"], l, k, r["states"], flush=True)
        with open(out, "a") as f:
            f.write(json.dumps(r) + "\n")
    print(round(time.time() - t0), 's', name, 'pictures', len(fbs), 'evaluations', t[0], flush=True) if mode == 'bank' else 0
    return t[0]


if mode == "bank":
    got = {}
    for f in sorted(glob.glob(str(P.ROOT / "runs/pair/*/*.pkl"))):
        r = P.Rec(ev, f)
        if r.derail:
            got.setdefault(r.pic, (r.fb, r.name))
    k = sorted(got)
    n = sum(look("bank", [got[q][0] for q in k[i:i + 30]], [got[q][1] for q in k[i:i + 30]], k[i:i + 30]) for i in range(0, len(k), 30))
    print("RESULT bank pictures", len(k), "evaluations", n, round(time.time() - t0), "s", flush=True)
else:
    from pair_gen import Gen, F, R
    seconds, part, of = float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    jobs, seen = [], set()
    for f in sorted(glob.glob(str(P.ROOT / "runs/pair/farm.*.jsonl")), key=lambda q: q[::-1]):
        for l in open(f):
            if l.startswith('{"pic"') and l.endswith("\n"):
                q = json.loads(l)
                if q["pic"] not in seen:
                    seen.add(q["pic"])
                    jobs.append((q["pic"], [q["tail"][i:i + 8] for i in range(0, len(q["tail"]), 8)] if isinstance(q["tail"], str) else q["tail"]))
    if mode == "wide":              # a few chosen inputs, all list ends of both buffers: <out> <seconds> <part> <of> 0 <tails.txt>
        jobs = [(l.split()[0], l.split()[1:]) for l in open(sys.argv[7])]
    else:
        jobs = [j for j in jobs if int(j[0], 16) % of == part][int(sys.argv[6]) if len(sys.argv) > 6 else 0:]
    g = Gen()
    m, HEAD, n, same = g.t.m, F.BASE + F.SHIFT, 0, 0
    print("jobs", len(jobs), flush=True)
    for pic, tail in jobs:
        if time.time() - t0 > seconds:
            break
        m.load(g.s[0])
        e = g.e[:HEAD] + [int(v, 16) for v in tail]
        m.movie(e + [R] * 400)
        while m.polls < len(e) - 9:
            m.frame()
        m.dma_log(True)
        fb, hit, nxt = b"", False, None
        for _ in range(40):
            fb = m.rdram(P.FB1, P.FBN)
            m.frame()
            if any(x[4] for x in m.dma_log(True)):
                hit = True
                break
        if hit:
            nxt = m.rdram(P.FB1, P.FBN)
            if nxt == fb:
                m.frame()
                nxt = m.rdram(P.FB1, P.FBN)
        if not hit:
            continue
        n += 1
        h = hashlib.md5(fb[640 * 158:640 * 196]).hexdigest()[:8]
        same += h == pic
        h2 = hashlib.md5(nxt[640 * 158:640 * 196]).hexdigest()[:8]
        two = [(fb, h)] + [(nxt, h2)] * (h2 != h)
        look("farm", [x[0] for x in two], [tail] * len(two), [x[1] for x in two])
        if n % 20 == 0:
            print(round(time.time() - t0), "s pictures", n, "same as noted", same, flush=True)
    print("RESULT farm pictures", n, "same as noted", same, round(time.time() - t0), "s", flush=True)
