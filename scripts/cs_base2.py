"""S-17: base states of a head at poll 2188 (Mario stands still at the elevator; idle polls can go in here), from power-on, fresh processes.  python scripts/cs_base2.py <processes> <heads> <settings>"""
import concurrent.futures as X, hashlib, json, subprocess, sys
import cs_lib as S, rf_menu
def run(a):
    h, s = a; e = rf_menu.make(*map(int, h.split(".")))[:2243]
    f = S.D / "base" / f"{hashlib.md5(str(e[:2189]).encode()).hexdigest()[:10]}_2189_{s}.z"
    if f.exists(): return "have " + f.name
    j = f.with_suffix(".json"); j.write_text(json.dumps(dict(head=e[:2189], at=2189, set=s, out=str(f))))
    p = subprocess.run([sys.executable, S.__file__, str(j)], cwd=S.n64.ROOT, capture_output=True, text=True); j.unlink()
    return h + " " + p.stdout + p.stderr[-300:]
with X.ThreadPoolExecutor(int(sys.argv[1])) as ex:
    for r in ex.map(run, [(h, s) for h in sys.argv[2].split(",") for s in sys.argv[3].split(",")]): print(r, flush=True)