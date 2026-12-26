"""S-17: base states at poll 2242 behind menu heads, from power-on, each in a fresh process, 8 at a time.  python scripts/cs_bases.py <heads 3.31,3.36> [settings]"""
import concurrent.futures as X, hashlib, json, subprocess, sys
import cs_lib as S
import rf_menu
def run(a):
    h, s = a; e = rf_menu.make(*map(int, h.split(".")))[:2243]
    f = S.D / "base" / f"{hashlib.md5(str(e).encode()).hexdigest()[:10]}_2243_{s}.z"
    if f.exists(): return "have " + f.name
    j = f.with_suffix(".json"); j.write_text(json.dumps(dict(head=e, at=2243, set=s, out=str(f))))
    p = subprocess.run([sys.executable, S.__file__, str(j)], cwd=S.n64.ROOT, capture_output=True, text=True); j.unlink()
    return h + " " + p.stdout + p.stderr[-300:]
with X.ThreadPoolExecutor(8) as ex:
    for r in ex.map(run, [(h, s) for h in sys.argv[1].split(",") for s in (sys.argv[2] if len(sys.argv) > 2 else "con12,con28").split(",")]): print(r, flush=True)