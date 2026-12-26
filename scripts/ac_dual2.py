"""S-09: every input that wrote and went on in setting rr (ac_dual.py) is played in the interpreter build from power-on, 5200 VI watched.  python scripts/ac_dual2.py <seconds> <parallel>  -> runs/ac/dual/<name>_interp.json"""
import glob, json, pathlib, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]; D = ROOT / "runs/ac/dual"
secs, par, t0, run, seen = float(sys.argv[1]), int(sys.argv[2]), time.time(), [], set()
while time.time() - t0 < secs or run:
    for q in [q for q in run if q[0].poll() is not None]:
        run.remove(q); r = json.load(open(q[1])); f = r["tasks"][0]["first"] if r["tasks"] else None
        print(pathlib.Path(q[1]).stem, "derail", r["derail"], "pic", r["pic"], "end", f and f[0], "flags", r["flagword"], "alive", r["alive"], "still", r["longest_after"], flush=True)
    if len(run) < par and time.time() - t0 < secs:
        for g in sorted(glob.glob(str(D / "*_rr.json"))):
            o = pathlib.Path(g.replace("_rr.json", "_interp.json"))
            if g in seen or o.exists(): continue
            try: r = json.load(open(g))
            except ValueError: continue
            seen.add(g)
            if int(r["flagword"], 16) & 0xA0 and r["alive"] and r["pic"] != "538dde79":      # that picture gives 62f862fa and a stopped game in ii, 3 of 3
                run.append((subprocess.Popen([sys.executable, str(ROOT / "verify/sp_review_play.py"), str(o), g.replace("_rr.json", ".json"), "opt=interp", "watch=5200"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL), str(o))); break
    time.sleep(2)
print("RESULT done", flush=True)
