"""S-09: play inputs found in the interpreter build from POWER-ON in another setting (fresh process each, verify/sp_review_play.py: input only).
    python scripts/ac_dual.py <seconds> <parallel> <setting: rr|interp|cpuinterp|rspinterp> <quick|watch>      reads runs/ac/dhits.*.jsonl -> runs/ac/dual/<name>_<setting>.json; resumable"""
import glob, hashlib, json, pathlib, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "runs/ac/dual"; D.mkdir(exist_ok=True)
secs, par, setting, watch = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
t0, run, seen = time.time(), [], set()
while time.time() - t0 < secs or run:
    for q in [q for q in run if q[0].poll() is not None]:
        run.remove(q)
        try:
            r = json.load(open(q[1]))
            f = r["tasks"][0]["first"] if r["tasks"] else None
            print(pathlib.Path(q[1]).stem, "want", q[2], "derail", r["derail"], "pic", r["pic"], "end", f and f[0], "flags", r["flagword"], "alive", r["alive"], "WRITE" if int(r["flagword"], 16) & 0xA0 else "", flush=True)
        except Exception as e:
            print(q[1], "no result", e, flush=True)
    if len(run) < par and time.time() - t0 < secs:
        todo = []
        for g in sorted(glob.glob(str(ROOT / "runs/ac/dhits.*.jsonl"))):
            for i, l in enumerate(open(g)):
                if l.endswith("\n"):
                    q = json.loads(l)
                    c = (str(q["plan"]["plan"]["early"]), str(q["late"]), q["pic"], str(q["plan"]["cam"]))
                    h = hashlib.md5("".join(q["tail"][:60]).encode()).hexdigest()
                    if h in seen: continue
                    f = D / f"d{g.split('.')[-2]}_{i}.json"
                    o = D / f"d{g.split('.')[-2]}_{i}_{setting}.json"
                    if o.exists(): seen.add(h); continue
                    todo.append((f, o, q, h))
        if todo:
            f, o, q, h = todo[0]; seen.add(h)
            f.write_text(json.dumps(q))
            a = [sys.executable, str(ROOT / "verify/sp_review_play.py"), str(o), str(f), "quick" if watch == "quick" else "watch=5200"] + ([] if setting == "rr" else ["opt=" + setting])
            run.append((subprocess.Popen(a, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL), str(o), q["end"]))
            continue
    time.sleep(1)
print("RESULT done", flush=True)
