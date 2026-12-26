"""S-02: build the fastest known route for a hit file automatically. Reads flags, stars and the moat bit after the landing and picks the stages.
    python scripts/rs_route.py hit <hit json> <name> <out movie json> [time factor]                    input only, no RAM write anywhere
    python scripts/rs_route.py forced <name> <addr hex> <hex|seed:N> <out movie json> [time factor]     forced junk, L2 test
Each stage runs 4 seeds as 4 processes (never more) and the fastest end state goes on. Save states are used for building only: the finished list must be replayed from
power-on with verify/replay_inputonly.py. Log: runs/rs/route_<name>.txt, parameters of every stage included. The searches have fixed seeds but a time limit,
so a second build can find a slightly different route; the written input list is what counts."""
import ast, json, pathlib, re, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
PY = sys.executable


def one(args, log):
    r = subprocess.run([PY] + [str(a) for a in args], cwd=ROOT, capture_output=True, text=True)
    log.write(f"$ {args}\n{r.stdout}\n{r.stderr[-1500:]}\n"); log.flush()
    return r


def remember(script, extra, text):
    """Keep the parameters of the best run of each stage for the next build."""
    names = re.findall(r"^(\w+): \d+ tries", text, re.M); b = [l for l in text.splitlines() if l.startswith("best")][-1]
    vals = ast.literal_eval(b[b.index("["):b.index("] vi") + 1])
    f = ROOT / "scripts/rs_known.json"; K = json.loads(f.read_text()) if f.exists() else {}
    for n, v in zip(names, vals):
        q = K.setdefault(script + (str(extra[0]) if "bridge" in script else "") + ":" + n, []); v = json.loads(json.dumps(v))
        if v in q: q.remove(v)
        q.insert(0, v); del q[12:]
    f.write_text(json.dumps(K, indent=0))


def best(script, st, secs, name, tag, log, extra=()):
    t = time.time(); ps = []
    for k in range(1, 5):
        out = f"rs_{name}_{tag}{k}"
        ps.append((out, subprocess.Popen([PY, f"scripts/{script}", st, str(k), str(secs), out, *map(str, extra)], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)))
    res = []
    for out, q in ps:
        o, e = q.communicate()
        log.write(f"$ {script} {st} {out}\n{o}\n{e[-800:]}\n")
        b = [l for l in o.splitlines() if l.startswith("best")]
        if b: res.append((int(re.findall(r" poll (\d+) ", b[-1])[-1]), out, o))
    log.flush()
    if not res: raise SystemExit(f"FAILED in stage {tag} ({script}), see runs/rs/route_{name}.txt")
    res.sort(); remember(script, extra, res[0][2])
    print(f"{tag:8s} poll {res[0][0]}   all seeds {[r[0] for r in res]}   {time.time() - t:.0f} s", flush=True)
    return res[0][1]


def main():
    a = sys.argv[1:]
    if a[0] == "hit": src, name, out = a[1:4]; land = ["scripts/rs_land.py", "hit", src, name]; rest = a[4:]
    else: name, addr, junk, out = a[1:5]; land = ["scripts/rs_land.py", "forced", name, addr, junk]; rest = a[5:]
    f = float(rest[0]) if rest else 1
    with open(ROOT / f"runs/rs/route_{name}.txt", "w") as log:
        r = one(land, log)
        if r.returncode: raise SystemExit("landing failed " + r.stderr[-300:])
        lj = ROOT / f"runs/rs/land_{name}.json"; L = json.loads(lj.read_text()); fl = int(L["flags"], 16)
        print(f"{name}: landing VI {L['vi']} poll {L['poll']} flags {L['flags']} stars {L['stars']} moat {'drained' if L['drained'] else 'full'}", flush=True)
        if not fl & 0xA0: raise SystemExit("no key 2 and upstairs door locked: this route cannot be used")
        st = f"rs_{name}"
        st = best("rs_dry.py", st, 40 * f, name, "moat", log) if L["drained"] else best("rs_wet.py", st, 30 * f, name, "moat", log)
        st = best("rs_bridge.py", st, 25 * f, name, "bridge", log, (-1 if L["drained"] else 1,))
        st = best("rs_lobby.py", st, 25 * f, name, "lobby", log)
        if L["stars"] >= 50: st = best("rs_up.py", st, 30 * f, name, "upstairs", log, (L["stars"],))
        r = one(["scripts/rs_finish.py", st, out, lj], log)
        print(r.stdout, r.stderr[-300:])


if __name__ == "__main__": main()
