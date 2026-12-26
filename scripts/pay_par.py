"""Run several pay_* commands at most five at a time and print their output in order.
    python scripts/pay_par.py "pay_more.py end op17" "pay_more.py tlb" ..."""
import pathlib
import subprocess
import sys

here = pathlib.Path(__file__).parent
jobs = sys.argv[1:]
while jobs:
    now, jobs = jobs[:5], jobs[5:]
    ps = [(j, subprocess.Popen([sys.executable, str(here / j.split()[0]), *j.split()[1:]], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)) for j in now]
    for j, p in ps:
        print("##", j)
        print(p.communicate(timeout=550)[0], flush=True)
