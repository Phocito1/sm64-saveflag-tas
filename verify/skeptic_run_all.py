"""Read-only: run the skeptic replay matrix, at most 3 processes at once.
    python verify/skeptic_run_all.py <log dir>"""
import pathlib
import subprocess
import sys

R = pathlib.Path(__file__).resolve().parents[1]
S = pathlib.Path(sys.argv[1])
MOVIE = str(R / "runs/trigger_natural.json")
menu = (S / "menu_edit10.txt").read_text().strip()
JOBS = {   # name: movie cpu rsp hook end edit
    "headset_int_int": (MOVIE, "int", "int", 0, 0, ""),
    "headset_rec_int": (MOVIE, "rec", "int", 0, 0, ""),
    "headset_rec_rec": (MOVIE, "rec", "rec", 0, 0, ""),
    "headset_hook": (MOVIE, "rec", "rec", 1, 0, ""),
    "headset_hook_rspint": (MOVIE, "rec", "int", 1, 0, ""),
    "stereo_edit_rec": (MOVIE, "rec", "rec", 0, 0, menu),
    "stereo_edit_hook_rspint": (MOVIE, "rec", "int", 1, 0, menu),
    "headset_original": ("orig", "rec", "rec", 1, 2530, ""),
    "headset_long": (MOVIE, "rec", "rec", 0, 2700, ""),
    "stereo_long": (MOVIE, "rec", "rec", 0, 2700, menu),
}
todo, live = list(JOBS.items()), []
while todo or live:
    while todo and len(live) < 3:
        name, (mv, c, r, h, end, ed) = todo.pop(0)
        live.append((name, subprocess.Popen([sys.executable, str(R / "verify/skeptic_replay.py"), mv, c, r, str(h),
                                             str(S / f"run_{name}.txt"), str(end), ed], stderr=open(S / f"err_{name}.txt", "w"))))
    for name, p in live[:]:
        try:
            p.wait(1)
            print(name, "exit", p.returncode, flush=True)
            live.remove((name, p))
        except subprocess.TimeoutExpired:
            pass
