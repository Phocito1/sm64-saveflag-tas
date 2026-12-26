"""S-14 battery: play stored runs from POWER-ON under many plausible console timings and count (a) glitch starts, (b) the write lands, (c) the run goes on / reaches the end.
    python scripts/co_battery.py <set> <run.json> [<run.json> ...]        play everything still missing (log runs/co/battery.jsonl, one line per play, resumable)
    python scripts/co_battery.py report [<run name part>]                 print the shares
Sets: quick (8 plays), full (all). A play is cut at VI 5250 (stage select runs 5400). Use end=full as an extra word for whole runs.
Processes at once: 3 while any scripts/ss_* or rf_* search is running, else 8 (env CO_MAX lowers it). Needs 6 GB free RAM.
What a share means: how often the file works when the timing is moved by amounts that the sources allow. It is NOT the chance on a console: the true console timing is one point (or a small cloud), and we do not know where."""
import json, os, pathlib, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "runs/co"
LOG = OUT / "battery.jsonl"
PY = str(ROOT / "external/venv/Scripts/python.exe")
B = "x4:1,x5:339"      # C0 = ii8 + sample clock tied to the video clock (documented) + SP DMA at the measured 3.7 bytes per CPU clock
# family, name, knobs. S = systematic (which machine is right?), J = jitter around a centre (does one machine repeat itself?)
CFG = [
 ("S", "ii8", ""), ("S", "c0", B),
 ("S", "aiclock", "x4:1"), ("S", "spdma", "x5:339"),
 ("J", "ii8_j1", "x8:1,x12:1"), ("J", "ii8_j2", "x8:2,x12:1"),
 ("J", "c0_j1", B + ",x8:1,x12:1"), ("J", "c0_j2", B + ",x8:2,x12:1"),
 # end of "quick"
 ("S", "p1", "x1:1"), ("S", "p8", "x1:8"), ("S", "s1", "x2:1"), ("S", "s8", "x2:8"),
 ("S", "c0_miss4", B + ",x11:4"), ("S", "c0_miss16", B + ",x11:16"),
 ("S", "c0_rdp5", B + ",x7:937500"), ("S", "c0_rdp10", B + ",x7:1875000"), ("S", "c0_rdp15", B + ",x7:2812500"),
 ("S", "ii8_rdp5", "x7:937500"), ("S", "ii8_rdp10", "x7:1875000"),
 ("S", "c0_ppm+30", B + ",x13:1460"), ("S", "c0_ppm-30", B + ",x13:-1460"),
 ("S", "c0_p60", B + ",x1:60"), ("S", "c0_s12", B + ",x2:12"),
 ("J", "ii8_J1", "x8:11,x9:12,x10:4,x12:4"), ("J", "ii8_J2", "x8:12,x9:12,x10:4,x12:4"), ("J", "ii8_J3", "x8:13,x9:12,x10:4,x12:4"),
 ("J", "c0_J1", B + ",x8:11,x9:12,x10:4,x12:4"), ("J", "c0_J2", B + ",x8:12,x9:12,x10:4,x12:4"), ("J", "c0_J3", B + ",x8:13,x9:12,x10:4,x12:4"),
 ("J", "c0_rdp10_J1", B + ",x7:1875000,x18:187500,x8:21,x12:2"), ("J", "c0_rdp10_J2", B + ",x7:1875000,x18:187500,x8:22,x12:2"),
]
QUICK = 8


def rows():
    return [json.loads(x) for x in LOG.read_text().splitlines() if x.strip()] if LOG.exists() else []


def limit():
    q = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ? { $_.CommandLine -match 'scripts[\\\\/](ss|rf)_' } | measure).Count; [int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)"], capture_output=True, text=True).stdout.split()
    other, free = int(q[0]), int(q[1])
    return 0 if free < 6 else min(int(os.environ.get("CO_MAX", 8)), 3 if other else 8)


def run(which, runs, full):
    cfg = CFG[:QUICK] if which == "quick" else CFG if which == "full" else [c for c in CFG if c[1] in which.split(",")]
    have = {(r["run"], r["cfg"], r["whole"]) for r in rows()}
    todo = [(c, r) for c in cfg for r in runs if (pathlib.Path(r).stem, c[1], full) not in have]
    print(len(todo), "plays to do", flush=True)
    live, lim, t = [], 0, 0
    while todo or live:
        if time.time() - t > 60:
            lim, t = limit(), time.time()
        for x in live[:]:
            if x[0].poll() is not None:
                live.remove(x)
                if x[3].exists():
                    r = json.loads(x[3].read_text())
                    r.update(cfg=x[1][1], fam=x[1][0], whole=full)
                    with LOG.open("a") as f:
                        f.write(json.dumps(r) + "\n")
                    x[3].unlink()
                    print(time.strftime("%H:%M"), r["run"], r["cfg"], "glitch", r["glitch"], "poll", r.get("poll"), "end", r.get("first", [0])[0], "write", r["land"], "flags", r["flags"], "alive", r["alive"], "reached", r["reached"], r["last_input_vi"], r["star"], r["sec"], "s", flush=True)
                else:
                    print("FAILED", x[1][1], x[2], flush=True)
        while todo and len(live) < lim:
            c, r = todo.pop(0)
            p = OUT / f"tmp_{os.getpid()}_{pathlib.Path(r).stem}_{c[1]}.json"
            a = [PY, "scripts/co_play.py", str(p), r, "sizes=len", "knobs=" + c[2], "end=5400" if "stagesel" in r else "end=5250"] + (["full=1"] if full else [])
            live.append((subprocess.Popen(a, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=(OUT / "battery.err").open("a")), c, r, p))
        time.sleep(1)


def report(part=""):
    R = [r for r in rows() if part in r["run"]]
    print(f"{'run':20}{'family':9}{'plays':>6}{'glitch':>8}{'write':>7}{'goes on':>9}{'list ends':>11}")
    for name in sorted({r["run"] for r in R}):
        for fam in "SJ":
            q = [r for r in R if r["run"] == name and r["fam"] == fam and not r["whole"]]
            if q:
                ok = [r for r in q if r["land"] and r["alive"] and r["reached"] is not False]
                print(f"{name:20}{fam:9}{len(q):6}{sum(r['glitch'] is not None for r in q):8}{sum(r['land'] for r in q):7}{len(ok):9}{len({r['first'][0] for r in q if 'first' in r}):11}   works in: {' '.join(r['cfg'] for r in ok)}")
        for r in R:
            if r["run"] == name and r["whole"]:
                print(f"    whole run, {r['cfg']}: reached {r['reached']}, last input VI {r['last_input_vi']}, star {r['star']}")


if __name__ == "__main__":
    if sys.argv[1] == "report":
        report(*sys.argv[2:3])
    else:
        run(sys.argv[1], [a for a in sys.argv[2:] if a != "end=full"], "end=full" in sys.argv)
