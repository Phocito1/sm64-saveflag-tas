"""S-17: cs_heads.py for many clock phases.  python scripts/cs_headsweep.py <processes> <heads> <settings>"""
import concurrent.futures as X, subprocess, sys
def run(s): p = subprocess.run([sys.executable, "scripts/cs_heads.py", s, "0", "1", sys.argv[2]], capture_output=True, text=True); return s + (" ERROR " + p.stderr[-200:] if p.returncode else " ok")
with X.ThreadPoolExecutor(int(sys.argv[1])) as ex:
    for r in ex.map(run, sys.argv[3].split(",")): print(r, flush=True)