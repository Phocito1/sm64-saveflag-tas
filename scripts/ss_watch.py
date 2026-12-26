"""S-11: takes every state hit of ss_steer.py and plays it from POWER-ON in a fresh process (ss_check.py). First the setting it was found in with a short watch; if the stage select opens, the other four settings with 5000 VI.
    python scripts/ss_watch.py <seconds>     -> runs/ss/chk/<id>.json (input), <id>.<set>.json (result), log lines"""
import glob, hashlib, json, pathlib, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]; O = ROOT / "runs/ss"; C = O / "chk"; C.mkdir(exist_ok=True)
PB = json.load(open(ROOT / "runs/su/prefix_best.json")); HEADIN, HN = PB["input"], PB["base"] + 53; t0, done = time.time(), {p.name.split(".")[0] for p in C.glob("*.*.json")}
def check(k, s, watch): subprocess.run([sys.executable, str(ROOT / "scripts/ss_check.py"), str(C / f"{k}.{s}.json"), str(C / f"{k}.json"), f"set={s}", f"watch={watch}"], capture_output=True, cwd=ROOT); return json.load(open(C / f"{k}.{s}.json"))
def show(r): return {a: r[a] for a in ("set", "derail", "select", "dbg", "alive", "end_vi", "tasks", "end")} | dict(writes=r["writes"][:4], odd=r["odd"][:4] if "odd" in r else None)
while time.time() - t0 < float(sys.argv[1]):
    for g in glob.glob(str(O / "hits.*.jsonl")):
        if len(pathlib.Path(g).name.split(".")) != 3: continue
        for l in reversed(list(open(g))):
            if not l.endswith("\n"): continue
            j = json.loads(l)
            if "tail" not in j or not j["HIT"] or not j["alive"] or not j["select"]: continue
            full = (HEADIN + ["00000000"] * 60)[:HN] + j["tail"]
            k = hashlib.sha1(json.dumps(j["tail"]).encode()).hexdigest()[:8]
            if k in done: continue
            done.add(k); json.dump(dict(input=full, hit=j), open(C / f"{k}.json", "w")); r = check(k, j["mode"], 400)
            print("CHECK", k, j["pic"], "state: select", j["select"], "alive", j["alive"], "| power-on:", show(r), flush=True)
            if r["select"]:
                for s in ("rr", "ri", "ir", "ii", "ii8"): print("   ", k, show(check(k, s, 5000)), flush=True)
    time.sleep(3)
