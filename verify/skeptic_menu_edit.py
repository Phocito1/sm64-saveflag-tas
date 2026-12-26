"""Read-only: find a minimal change of the menu part that keeps stereo selected through the same sound menu, so that the
input from poll 220 on stays byte-identical. Prints edits and the state at Castle Grounds load for each.
    python verify/skeptic_menu_edit.py"""
import json
import pathlib
import subprocess
import sys

R = pathlib.Path(__file__).resolve().parents[1]
S = pathlib.Path(sys.argv[1])
f = [int(v, 16) for v in json.loads((R / "runs/trigger_natural.json").read_text())["input"]]
OPTIONS = {"headset": None}
for n in (8, 10, 12, 14, 16):
    new = {}
    for i in range(151, 170):
        k = i - 151
        x = 0x88 if k < n else 0
        y = 0x78 if k < 3 else 0
        a = 0x80000000 if k >= n and i % 2 == 0 else 0
        new[i] = a | x << 8 | y
    for i in range(170, 182):             # finish the leftward move so the cursor ends in the same column
        k = i - 170
        new[i] = (0x88 if k < 12 - n else 0) << 8 | (0x78 if k < 3 else 0)
    OPTIONS[f"stereo{n}"] = new
for name, new in OPTIONS.items():
    e = "" if new is None else ",".join(f"{i}:{v:08x}" for i, v in new.items() if v != f[i])
    log = S / f"menu_{name}.txt"
    subprocess.run([sys.executable, str(R / "verify/skeptic_replay.py"), str(R / "runs/trigger_natural.json"), "rec", "rec", "0",
                    str(log), "400", e], check=True)
    lines = log.read_text().splitlines()
    print(name, [x for x in lines if x.startswith("sound mode")], [x for x in lines if x.startswith("poll 230")], lines[-1][-60:])
    print("   edit", e)
