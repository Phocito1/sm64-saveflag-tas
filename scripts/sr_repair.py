"""S-19: repair hits. A steering hit writes the debug byte, but later derailed tasks often stop the game. Take each distinct hit, measure in how many of the 12 phases its first list end is the same, then change only
the presses around and after the derail (tail polls ln-7 .. ln+9) in cm0 and look for plays that live; those are played in all 12 phases. SEARCH ONLY (states; controller input only, no RAM write).
    RF_HEAD=1.14 python scripts/sr_repair.py <seconds> <seed> [least number of phases with the same end, 6]   -> runs/sr/repair.<seed>.jsonl (hits that live), runs/sr/rstab.jsonl (phase stability of hits), runs/sr/rtry.<seed>.jsonl (all plays)"""
import pathlib, sys
SRCF = pathlib.Path(__file__).with_name("sr_steer.py").read_text(); least = int(sys.argv[3]) if len(sys.argv) > 3 else 6; sys.argv = sys.argv[:3]
exec(compile(SRCF[:SRCF.index("say = 0\n")], "sr_steer", "exec"))
from n64 import CL, CR
A, B, Z_ = 0x8000, 0x4000, 0x2000
RS, out, tr = D / "rstab.jsonl", open(D / f"repair.{seed}.jsonl", "a"), open(D / f"rtry.{seed}.jsonl", "a"); dr = S.Con(s1, True)
key = lambda j: "/".join(map(str, (j["pic"], j["end"], j["plan"]["plan"]["d"], "".join(j["tail"][-20:]))))


def live(q): return bool(q and q["select"] and q["alive"] and any(b[1] for b in q["byte"]))


def at(st, e, stop):
    dr.load(st); m = dr.m; m.movie(e + [R] * 6000)
    while m.polls < stop: m.frame()
    return dr.save()


def stability():
    """first list end of every distinct hit in the 12 phases"""
    K = {}
    if RS.exists():
        for l in open(RS):
            if l.endswith("\n"): j = json.loads(l); K[j["key"]] = j
    H = {}
    for g in sorted(glob.glob(str(D / "hits.*.jsonl"))):
        for l in open(g):
            if l.endswith("\n"):
                j = json.loads(l)
                if j["cm0"] and any(b[1] for b in j["cm0"]["byte"]): H.setdefault(key(j), j)
    G = collections.defaultdict(list); grp = lambda k: k.rsplit('/', 1)[0]      # one hit per picture, end and delay first; the rest only when that one is stable
    for k, v in K.items(): G[grp(k)].append(v['same'])
    for i, (k, j) in enumerate(H.items()):
        if k in K or G[grp(k)] and max(G[grp(k)]) < least or int(hashlib.md5(grp(k).encode()).hexdigest(), 16) % NP != seed % NP: continue
        d = j["plan"]["plan"]["d"]; delay(d); u = [int(v, 16) for v in j["tail"]]; en = {}
        for s in PH: a = sound(s, base_d(s, d), u, len(u)); en[s] = a[0] if a else 0
        K[k] = dict(key=k, same=sum(v == en[s1] for v in en.values()), ends={s: hex(v) for s, v in en.items()}); open(RS, "a").write(json.dumps(K[k]) + "\n"); G[grp(k)].append(K[k]["same"]); print("STAB", k[:22], d, K[k]["same"], sorted(set(K[k]["ends"].values())), flush=True)
    return [(K[k]["same"], k, j) for k, j in H.items() if k in K and K[k]["same"] >= least]


NP = 3; DONE = collections.Counter(); best = 0
while time.time() - t0 < secs:
    H = stability()
    if not H: print("no stable hit yet", flush=True); time.sleep(60); continue
    same, k, j = max(H, key=lambda h: h[0] / (1 + DONE[h[1]] / 60) * rng.uniform(.6, 1)); d = j["plan"]["plan"]["d"]; delay(d); u = [int(v, 16) for v in j["tail"]]; ln = len(u); dr.set(s1); base = u + [R] * 12; st = at(B1, H0 + base, HEAD + ln - 8)
    for _ in range(30):
        if time.time() - t0 > secs: break
        v = list(base); ch = []
        for _ in range(rng.choice((1, 1, 2, 2, 3))):
            x, b = rng.randint(ln - 7, ln + 9), rng.choice((CD, CD, CU, CL, CR, A, B, Z_)); v[x] ^= b << 16; ch.append((x - ln, b))
        if rng.random() < .3: x = rng.randint(ln - 6, ln + 6); v[x] = v[x] & 0xFFFF0000 | rng.choice((0x7F00, 0x007F, 0x8100, 0x0081)); ch.append((x - ln, "stick"))
        DONE[k] += 1; n["tries"] += 1; q = final(st, H0 + v, HEAD + ln); w1 = bool(q) and any(b[1] for b in q["byte"]); n["byte kept"] += w1; ok = live(q)
        tr.write(json.dumps(dict(pic=j["pic"], d=d, end=q and q["end"], ch=ch, byte=w1, live=ok, odd=q and q["odd"], select=q and q["select"])) + "\n"); tr.flush()
        if not ok: continue
        n["live in cm0"] += 1; good, r = [s1], {}
        for s in PH[1:]:
            dr.set(s); r[s] = q2 = final(base_d(s, d), H0 + v, HEAD + ln)
            if live(q2): good.append(s)
            if len(r) >= 5 and len(good) + 11 - len(r) < 6: break
        dr.set(s1); n[f"good in {len(good)}"] += 1; best = max(best, len(good)); print("GOOD", len(good), "of 12", j["pic"], q["end"], "d", d, "select", q["select"], ch, good, {s: (z and z["end"], z and z["odd"][:2]) for s, z in r.items() if s not in good}, flush=True)
        out.write(json.dumps(dict(pic=j["pic"], place=j["place"], head=F.HTAG, end=q["end"], st=j["st"], target=j["target"], cm0=q, good=good, played=[s1, *r], phases=r, plan=j["plan"], tail=[f"{x:08x}" for x in v], repair=ch)) + "\n"); out.flush()
    print(round(time.time() - t0), dict(n), "best", best, "stable hits", len(H), flush=True)
print("RESULT", seed, dict(n), "best", best, flush=True)
