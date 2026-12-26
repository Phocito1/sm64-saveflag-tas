"""S-08: runs the search with at most <slots> emulators: picture search (xh_fast.py), steering of the best places (xh_steer.py), checks from power-on (xh_check.py). Stops only its own children.
    python scripts/xh_boss.py <seconds> <slots> <first seed>      log runs/xh/boss.log; make the file runs/xh/stop to end it"""
import collections, glob, json, pathlib, subprocess, sys, time, os
ROOT = pathlib.Path(__file__).resolve().parents[1]
D, t0 = ROOT / "runs/xh", time.time()
secs, slots, seed = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
run, log, busy, say = [], open(D / "boss.log", "a"), collections.Counter(), 0


def good(h):
    return bool(int(h[1], 16) & 0x200 and h[2] < 50)


def value(j, c):                                               # same as in xh_lib.py
    if c["bad"] >= 4 and not c["hits"]:
        return 0
    return sum(h[4] * h[5] * (1 if good(h) else .02) for h in j["hits"]) / (1 + c["sounds"] * j["pot"] * .12 + (c["hits"] / 3) ** 2)


def lines(pat):
    for g in sorted(glob.glob(str(D / pat))):
        for i, l in enumerate(open(g)):
            if l.endswith("\n"):
                yield g, i, l


def start(kind, args, env, name):
    o = open(D / f"log/{name}.log", "w")
    p = subprocess.Popen([sys.executable, str(ROOT / "scripts" / args[0])] + args[1:], cwd=ROOT, env={**os.environ, **env}, stdout=o, stderr=subprocess.STDOUT)
    run.append((kind, p, name, time.time()))
    return p


def say_(*a):
    print(round(time.time() - t0), *a, file=log, flush=True)


(D / "log").mkdir(exist_ok=True)
(D / "stop").unlink(missing_ok=True)
fasthead = 0
try:
    while time.time() - t0 < secs and not (D / "stop").exists():
        for q in run[:]:
            if q[1].poll() is not None or q[0] != "fast" and time.time() - q[3] > 700 or time.time() - q[3] > 1900:
                q[1].kill()
                run.remove(q)
                say_("end", q[2], q[1].poll())
        slots = int((D / "slots").read_text()) if (D / "slots").exists() else slots        # can be changed while it runs
        while len(run) > slots and any(q[0] == "fast" for q in run):
            f = [q for q in run if q[0] == "fast"][0]
            f[1].kill(); f[1].wait()
            run.remove(f)
        n = collections.Counter(q[0] for q in run)
        # checks from power-on
        used, todo = collections.Counter(), []
        for g, i, l in lines("hits.*.jsonl"):
            j = json.loads(l)
            c = D / "po" / f"{pathlib.Path(g).stem}_{i}.json"
            k = j["pic"], j["flags"], str(j["odd"][1:3])
            if not j["key"]:
                continue
            if c.exists():
                used[k] += 1
            else:
                todo.append((k, j["stars"] >= 50, not j["alive"], c, l))
        todo = sorted([(used[k], many, dead, str(c), l) for k, many, dead, c, l in todo if used[k] < 3 and not (used[k] and (many or not int(k[1], 16) & 0x200))])
        while todo and n["check"] < 2:
            if len(run) >= slots:
                f = [q for q in run if q[0] == "fast"]
                if not f:
                    break
                f[0][1].kill(); f[0][1].wait()
                run.remove(f[0])
            c, l = pathlib.Path(todo[0][3]), todo.pop(0)[4]
            c.write_text(l)
            start("check", ["xh_check.py", "one", str(c), str(c.with_suffix(".txt")), "5200"], {}, "check_" + c.stem)
            n["check"] += 1
        # steering
        P, C = {}, collections.defaultdict(collections.Counter)
        for g, i, l in lines("fplaces.*.jsonl"):
            j = json.loads(l)
            P[j["pic"]] = j
        for g, i, l in lines("st.*.jsonl"):
            j = json.loads(l)
            for k in ("sounds", "hits", "bad"):
                C[j["pic"]][k] += j[k]
        now = collections.Counter(q[2].split("_")[1] for q in run if q[0] == "steer")
        V = sorted(((value(P[p], C[p]) / (1 + 2 * now[p]), p) for p in P), reverse=True)
        while V and (V[0][0] > 3e-4 and n["steer"] < 5 ):
            if len(run) >= slots:                             # make room: stop the oldest picture search
                f = [q for q in run if q[0] == "fast" and time.time() - q[3] > 240]
                if not f:
                    break
                f[0][1].kill(); f[0][1].wait()
                run.remove(f[0])
            v, p = V.pop(0)
            seed += 1
            say_("steer", p, "head", P[p]["head"], "value %.1e" % v, P[p]["hits"][:2], dict(C[p]))
            start("steer", ["xh_steer.py", "260", str(seed), p], {"XH_HEAD": P[p]["head"]}, f"steer_{p}_{seed}")
            n["steer"] += 1
        if time.time() - t0 < secs - 200:
            while len(run) < slots:
                seed += 1
                fasthead = fasthead % 4 + 1                    # heads 1 to 4: 37 of 40 drawn pictures were right (xh_vwalk.py), head 0 was not good
                start("fast", ["xh_hot.py", "1800", str(seed)], {"XH_HEAD": str(fasthead)}, f"hot_{fasthead}_{seed}")
        if time.time() - say > 60:
            say = time.time()
            h = [json.loads(l) for _, _, l in lines("hits.*.jsonl")]
            say_("running", dict(n), "places", len(P), "drained and under 50 stars", sum(any(good(x) for x in j["hits"]) for j in P.values()), "sounds", sum(c["sounds"] for c in C.values()), "hits", len(h), "key", sum(x["key"] for x in h), "alive", sum(bool(x["key"] and x["alive"]) for x in h))
        time.sleep(3)
finally:
    for q in run:
        q[1].kill()
    say_("stopped")
