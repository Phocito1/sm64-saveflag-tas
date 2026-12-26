"""Skeptic: how fixed is the sound clock's phase after a cold power-on? Own build, power-on, no input needed. The two crystals are set apart by some ppm.
Phase = time of the first AI_BITRATE store after the last VI line-length store (one per picture), in Count, and modulo one stereo frame.
    python verify/cv_phase.py            -> runs/cv_review/phase.jsonl (one process at a time)"""
import json, pathlib, re, subprocess, sys
R = pathlib.Path(__file__).resolve().parents[1]
O = R / "runs/cv_review/boot"
O.mkdir(parents=True, exist_ok=True)
res = []
jobs = [(f"4:{round(48.681818 * p)}", f"video crystal {p:+} ppm") for p in (0, 1, -1, 2, -2, 5, -5, 10, -10, 20, -20, 30, -30)] + [(f"5:{n}", f"cartridge DMA +{n} clocks") for n in (1, 2, 4, 8, 16)]
for k, what in jobs:
    log = O / f"ph_{k.replace(':', 'k')}.txt"
    if not log.exists() or " END " not in log.read_text():
        subprocess.run([sys.executable, str(R / "verify/cv_play.py"), str(R / "runs/console_run_3.json"), str(log), "n64headless_cv", "0", "0", "150", k], capture_output=True)
    t = log.read_text()
    ev = lambda w: eval(re.search(w + r" (\[.*?\]) \(Count", t)[1])
    b = ev("AI_BITRATE")[0][0]
    v = [x for x, _ in ev("VI line length write") if x < b][-1]
    res.append(dict(knob=k, what=what, bitrate=b, last_vi=v, after=b - v))
    r = res[-1]
    d = r["after"] - res[0]["after"]
    r["shift"] = d
    r["phase"] = round(d % 1465.504, 1)
    print(json.dumps(r), flush=True)
(R / "runs/cv_review/phase.jsonl").write_text("\n".join(map(json.dumps, res)) + "\n")
