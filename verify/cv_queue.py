"""Skeptic queue: 6 processes, resumable, logs runs/cv_review/play/<job>.txt.   python verify/cv_queue.py [processes]"""
import concurrent.futures as X, json, pathlib, subprocess, sys
R = pathlib.Path(__file__).resolve().parents[1]
O = R / "runs/cv_review/play"
O.mkdir(parents=True, exist_ok=True)
CM, AX = "n64headless_cm", "n64headless_ax"
AI = {"cm": (32, 5), "cmg": (32, 7), "con12": (12, 0), "con28": (28, 0), "ii8": (2, 0), "ii": (0, 0)}


def stereo(n):
    """Own stereo control: take the stick movement to the right out of the option menu, so the A press lands on the first entry (Stereo)."""
    src, dst = R / f"runs/console_run_{n}.json", R / f"runs/cv_review/stereo_{n}.json"
    if not dst.exists():
        e = [int(v, 16) for v in json.load(open(src))["input"]]
        c = list(e)
        left = [i for i in range(164, 175) if e[i] >> 8 & 0xFF]
        for i in range(164, 175):
            c[i] &= 0xFFFF00FF
        for q in range(len(left)):
            c[150 + q] = 0x8000
        json.dump(dict(input=[f"{v:08x}" for v in c]), open(dst, "w"))
    return dst


def cm(name, mv, model, ph=0, extra="", stop=14000, exp=0):
    a, x = AI[model]
    t = f"{name}.{model}_{ph}{'_' + extra.replace(':', 'k').replace(',', '_') if extra else ''}{'_8mb' if exp else ''}"
    return t, [str(mv), CM, "0", str(exp), str(stop), f"3:{a},4:{ph},5:{x}" + ("," + extra if extra else "")]


run = lambda n: R / f"runs/console_run_{n}.json"
lib = lambda n: R / f"runs/library/{n}.json"
J = []
for ph in (0, 1435, 30, 733, 1099):
    J.append(cm("run3", run(3), "cm", ph))
J += [cm("run4", run(4), "cm", 60), cm("run5", run(5), "cm", 366), cm("run6", run(6), "con12"), cm("run6", run(6), "con28"), cm("run1", run(1), "cm", 0), cm("run5", run(5), "con12")]
J += [cm("stereo3", stereo(3), "cm", 0), cm("stereo1", stereo(1), "cm", 0), cm("stereo4", stereo(4), "cm", 60), cm("stereo5", stereo(5), "cm", 366), cm("stereo6", stereo(6), "con28")]
J += [cm("run3", run(3), "cm", 0, exp=1)]
# S-15 table with the ax library
ax = lambda n, k, rec=0, stop=14000: (f"ax_{n}.{'rr' if rec else 'ii'}{k}", [str(lib(n)), AX, str(rec), "0", str(stop), f"3:{k}"])
J += [ax("saveflag_rf4", 12), ax("saveflag_ac2", 28), ax("saveflag_rf3", 12), ax("saveflag_rf3", 28), ax("saveflag_ac2", 12, stop=5700), ax("saveflag_rf4", 28), ax("stagesel_direct_1", 12, stop=6500), ax("stagesel_direct_1", 28), ax("saveflag_rf3", 2), ax("saveflag_rf3", 4), ax("saveflag_rf3", 13, 1)]
J += [cm("run1", run(1), m) for m in ("con12", "con28", "ii8", "cmg")] + [cm("run1", run(1), "cm", p) for p in (366, 733, 1099, 30, 1435)]
J += [cm("run4", run(4), "cm", 0, "1:1"), cm("run5", run(5), "cm", 0), cm("us1key", R / "runs/cs/us1key.json", "cm", 0, stop=18000)]
J += [cm("rf4", lib("saveflag_rf4"), "cm", 30), cm("ac2", lib("saveflag_ac2"), "cm", 366)]
S = 5400
J += [cm("rf4s", lib("saveflag_rf4"), "cm", p, stop=S) for p in (0, 1435, 366, 733, 1099, 8, 15, 23, 1443, 1450, 1458)]
J += [cm("ac2s", lib("saveflag_ac2"), "cm", p, stop=S) for p in (0, 30, 1435, 733, 1099)]
J += [cm("rf3s", lib("saveflag_rf3"), "cm", 0, stop=S), cm("v3s", lib("saveflag_v3"), "cm", 0, stop=S), cm("direct1s", lib("stagesel_direct_1"), "cm", 0, stop=S)]
J += [cm("run3", run(3), "cmg", 0)] + [cm("run3", run(3), "cm", p) for p in (8, 15, 23, 1443, 1450, 1458)]
J += [cm("run3s", run(3), "cm", p, stop=S) for p in (60, 100, 200, 300, 366, 450, 550, 650, 850, 950, 1200, 1300, 1400)]
J += [cm("run6s", run(6), "cm", 0, stop=S)]
J += [cm("run4s", run(4), "cm", p, stop=S) for p in (100, 200, 300, 366, 550, 650)] + [cm("run5s", run(5), "cm", p, stop=S) for p in (60, 100, 200, 300, 550, 650)]


def go(j):
    name, a = j
    log = O / f"{name}.txt"
    if log.exists() and " END " in log.read_text():
        return name + " (kept)"
    p = subprocess.run([sys.executable, str(R / "verify/cv_play.py"), a[0], str(log)] + a[1:], capture_output=True, text=True, creationflags=0x4000)
    return name if not p.returncode else f"{name} ERROR {p.stderr[-400:]}"


if __name__ == "__main__":
    names = [j[0] for j in J]
    assert len(set(names)) == len(names)
    print(len(J), "jobs", flush=True)
    with X.ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as ex:
        for f in X.as_completed([ex.submit(go, j) for j in J]):
            print(f.result(), flush=True)
