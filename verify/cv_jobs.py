"""Skeptic: writes runs/cv_review/jobs.txt in order of importance.   python verify/cv_jobs.py"""
import cv_queue as Q
R, W = Q.R, Q.R / "runs/cv_review"
F, S = 14000, 5400
CV = "n64headless_cv"
J = []
add = lambda j: J.append("|".join([j[0]] + j[1]))
cv = lambda n, mv, k="-", stop=S, exp=0: add((f"cv_{n}.{k.replace(':', 'k').replace(',', '_') if k != '-' else 'base'}{'_8mb' if exp else ''}", [str(mv), CV, "0", str(exp), str(stop), k]))
run, lib, cm, ax = Q.run, Q.lib, Q.cm, Q.ax
for ph in (0, 1435, 30, 733, 1099):
    add(cm("run3", run(3), "cm", ph))
add(cm("run4", run(4), "cm", 60))
cv("run3", run(3), stop=F)
add(cm("run5", run(5), "cm", 366))
add(cm("run6", run(6), "con12"))
add(cm("run6", run(6), "con28"))
add(ax("saveflag_rf4", 12))
add(ax("saveflag_ac2", 28))
# freezes and no-writes of the S-15 table
for a in (("saveflag_rf3", 12), ("saveflag_rf3", 28), ("saveflag_rf4", 28), ("stagesel_direct_1", 12), ("stagesel_direct_1", 28), ("saveflag_ac2", 12), ("saveflag_rf3", 4)):
    add(ax(*a, stop=5700))
add(ax("saveflag_rf3", 13, 1, stop=5700))
add(cm("run1", run(1), "cm", 0))
add(cm("run5", run(5), "con12"))
add(cm("run4", run(4), "cm", 0, "1:1"))
for n, m, p in ((3, "cm", 0), (1, "cm", 0), (4, "cm", 60), (5, "cm", 366), (6, "con28", 0)):
    add(cm(f"stereo{n}", Q.stereo(n), m, p, stop=F if n == 3 else S))
# own build: other wrap, late opening beats, real crystals, small cartridge delays, 8 MB
for k in ("2:1", "3:22", "4:1460", "4:-1460", "4:487", "4:-487", "4:974", "4:-974", "4:243", "4:-243", "4:730", "4:-730", "5:1", "5:2", "5:5", "1:711", "1:755"):
    cv("run3", run(3), k)
cv("run3", run(3), exp=1)
cv("run4", run(4), "1:60")
cv("run5", run(5), "1:366")
add(cm("run1", run(1), "con12"))
add(cm("run1", run(1), "con28", stop=S))
for m, p in (("ii8", 0), ("cmg", 0), ("cm", 366), ("cm", 733), ("cm", 1099), ("cm", 30), ("cm", 1435)):
    add(cm("run1s", run(1), m, p, stop=S))
add(cm("run5s", run(5), "cm", 0, stop=S))
add(cm("run6s", run(6), "cm", 0, stop=S))
add(cm("run3s", run(3), "cmg", 0, stop=S))
for p in (15, 23, 8, 1443, 1450, 1458):
    add(cm("run3s", run(3), "cm", p, stop=S))
add(cm("us1key", R / "runs/cs/us1key.json", "cm", 0, stop=16200))
for n, ps in (("rf4", (0, 30, 1435, 366, 733, 1099)), ("ac2", (0, 366, 30, 733))):
    for p in ps:
        add(cm(n + "s", lib("saveflag_" + n), "cm", p, stop=S))
for n in ("saveflag_rf3", "saveflag_v3", "stagesel_direct_1"):
    add(cm(n + "s", lib(n), "cm", 0, stop=S))
for p in (60, 100, 200, 300, 366, 550, 650):
    add(cm("run3s", run(3), "cm", p, stop=S))
for n, ps in ((4, (100, 200, 300, 366, 550, 650)), (5, (60, 100, 200, 300, 550, 650))):
    for p in ps:
        add(cm(f"run{n}s", run(n), "cm", p, stop=S))
assert len({j.split("|")[0] for j in J}) == len(J)
(W / "jobs.txt").write_text("\n".join(J) + "\n")
if not (W / "limit.txt").exists():
    (W / "limit.txt").write_text("5")
print(len(J), "jobs, VI at most", sum(int(j.split("|")[5]) for j in J))



