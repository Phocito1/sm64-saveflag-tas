"""S-19: the same glitch input behind other menu inputs, for phases where a run fails (idea of cs_partner.py, S-17). For each menu head: state at poll 2188 from power-on, then idle polls d and the late C-down pattern are varied;
sounds with the wanted list end are played with real pictures. SEARCH ONLY (states, input only, no RAM write).
    RF_HEAD=1.14 python scripts/sr_partner.py <seconds> <seed> <hits file:line> <phase> [head,head,...]    -> runs/sr/partner.<seed>.jsonl"""
import pathlib, sys
SRCF = pathlib.Path(__file__).with_name("sr_steer.py").read_text(); hit, want_s = sys.argv[3], sys.argv[4]; heads = sys.argv[5].split(",") if len(sys.argv) > 5 else []; sys.argv = sys.argv[:3]
exec(compile(SRCF[:SRCF.index("say = 0\n")], "sr_steer", "exec"))
import rf_menu
g, i = hit.rsplit(":", 1); j = json.loads(open(g).readlines()[int(i)]); u0 = [int(v, 16) for v in j["tail"]]; ln = len(u0); E0 = int(j["end"], 16); d0 = j["plan"]["plan"]["d"]
if not heads:
    heads = ["1.22", json.load(open(n64.ROOT / "runs/console_run_5.json"))["head"]]
    for f in sorted(glob.glob(str(n64.ROOT / f"runs/cs/heads.{want_s}.*.jsonl"))) or sorted(glob.glob(str(n64.ROOT / "runs/cs/heads.cm366.*.jsonl"))):
        for l in open(f):
            q = json.loads(l); h = f"{q['seed']}.{q['i']}"
            if q["snd"] == 1 and h not in heads: heads.append(h)
out = open(D / f"partner.{seed}.jsonl", "a"); dr = S.Con(want_s, True); DL = sorted(range(0, 40, 3), key=lambda d: abs(d - d0)); late = [k for k in range(ln - 15, ln) if u0[k] >> 16 & CD]
PAT = [late] + [p for p in ([], [55], [54, 59], [53, 56], [57], [54, 57, 60], [53, 57], [56, 59]) if p != late]
print("heads", heads, "end", hex(E0), "d", d0, "late", late, flush=True)
for h in heads:
    if time.time() - t0 > secs: break
    H = rf_menu.make(*map(int, h.split(".")))[:HEAD0]; assert H[STAND:] == HH[STAND:], h
    st0 = w.base(H, STAND + 1, want_s); ends_seen = collections.Counter(); w.set(want_s)
    for d in DL:
        e = H[:STAND] + [0] * d + H[STAND:]; w.set(want_s); w.load(st0); w.m.movie(e + [R] * 400)
        while w.m.polls < HEAD0 + d - 1: w.m.frame()
        st = w.save(); HEAD, H0 = HEAD0 + d, e
        for p in PAT:
            u = [v & ~(CD << 16) if k >= ln - 15 else v for k, v in enumerate(u0)]
            for k in p: u[k] |= CD << 16
            w.set(want_s); a = sound(want_s, st, u, ln); n["sounds"] += 1
            if not a: continue
            ends_seen[hex(a[0])] += 1
            if a[0] != E0: continue
            dr.set(want_s); q = final(st, H0 + u, HEAD + ln); ok = bool(q and q["select"] and q["alive"] and any(b[1] for b in q["byte"])); n["played"] += 1; n["live"] += ok
            out.write(json.dumps(dict(head=h, phase=want_s, d=d, late=p, live=ok, play=q, hit=hit, tail=[f"{v:08x}" for v in u])) + "\n"); out.flush(); print("LIVE" if ok else "PLAY", h, "d", d, p, q and (q["end"], q["byte"][:1], q["odd"][:2], q["select"]), flush=True)
        if len(ends_seen) and all(int(x, 16) > 0x1D4000 or x == "0x0" for x in ends_seen) and d == DL[2]: print(h, "other buffer"); break
    print(round(time.time() - t0), h, "ends", ends_seen.most_common(8), dict(n), flush=True)
print("RESULT", dict(n), flush=True)
