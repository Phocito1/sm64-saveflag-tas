"""Skeptic: compare the claimed file with v2 and the final copies, build my own stereo control, write job list 1."""
import json
import pathlib
import subprocess
import sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "runs/aw_review"
D.mkdir(parents=True, exist_ok=True)
rd = lambda p: [int(v, 16) for v in json.load(open(ROOT / p))["input"]]
a, b = rd("runs/saveflag_run_aw_1.json"), rd("runs/final/saveflag_run_v2_checked.json")
print("keys", {k: (v if len(str(v)) < 300 else "...") for k, v in json.load(open(ROOT / "runs/saveflag_run_aw_1.json")).items()})
print("lengths", len(a), len(b))
for i in range(len(a)):
    if a[i] != b[i]:
        print("poll", i + 1, f"{b[i]:08x} -> {a[i]:08x}")
for n in ("saveflag_run_v2_checked", "saveflag_run_aw1_checked", "saveflag_run_v3_checked"):
    c = rd(f"runs/final/{n}.json")
    print(n, "same as aw_1", c == a, "same as v2", c == b, "len", len(c), "differs from aw_1 at", sum(x != y for x, y in zip(c, a)), "first", next((i + 1 for i, (x, y) in enumerate(zip(c, a)) if x != y), None))
u = rd("runs/ext_review/us1key_plain.json")
print("published plain movie polls", len(u), "last input", max(i for i, v in enumerate(u) if v) + 1)
print("opposing or impossible stick values", sum(1 for v in a if (v >> 8 & 0xFF) == 0x80 or (v & 0xFF) == 0x80), "polls with unused bits", sum(1 for v in a if v & 0x00C00000))
subprocess.run([sys.executable, "verify/ext_review_stereo.py", "runs/saveflag_run_aw_1.json", "runs/aw_review/aw1_stereo.json"], cwd=ROOT)
R = "verify/replay_inputonly.py"
jobs = [[f"runs/aw_review/{o}.txt", R, m, f"runs/aw_review/{o}.txt", s] for o, m, s in (
    ("aw1_a", "runs/saveflag_run_aw_1.json", "runs/aw_review/aw1"), ("aw1_b", "runs/saveflag_run_aw_1.json", "-"),
    ("aw1_stereo", "runs/aw_review/aw1_stereo.json", "-"), ("us1key", "runs/ext_review/us1key_plain.json", "runs/aw_review/us"))]
(D / "jobs1.json").write_text(json.dumps(jobs))

