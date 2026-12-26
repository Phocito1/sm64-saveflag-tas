"""S-12: state hits -> full lists from power-on -> verify/xr_play.py (fresh process, whitelist, real pictures, 5000 VI watch).
    python scripts/rf_check.py <processes> <settings, comma separated> <hit files, comma separated or @list of lists> [knobs tag=j:4000 ...] [watch=5000]      -> runs/rf/po/<name>.<setting>.json (kept; done ones are skipped)"""
import glob, json, os, subprocess, sys, time
os.environ["RF_HEAD"] = "2.6"
import rf_lib as F
D = F.D / "po"; D.mkdir(exist_ok=True)
CR = dict(rr="rr", ri="ri", ir="ir", ii="ii", ii8="ii")


def lists(fs):
    """[(name, list file)]; hits with the same (tail) once, alive ones only"""
    out, had = [], set()
    for f in fs:
        if f.endswith(".json"):
            out.append((f.replace("\\", "/").split("/")[-1][:-5], f)); continue
        for i, l in enumerate(open(f)):
            j = json.loads(l)
            if not (j.get("changed") and j.get("alive")) or str(j["tail"]) in had: continue
            had.add(str(j["tail"]))
            name = f.replace("\\", "/").split("/")[-1].replace("hits.", "h").replace(".jsonl", "") + f"_{i}"
            p = D / f"{name}.list.json"
            if not p.exists():
                assert j["head"] == F.HTAG
                p.write_text(json.dumps(dict(input=[f"{v:08x}" for v in F.H0 + F.tail(j["tail"])], source=name, kind="input only from power-on; found from a save state", predicted=j["pred"], set=j["set"])))
            out.append((name, str(p)))
    return out


if __name__ == "__main__":
    k, sets, fs = int(sys.argv[1]), sys.argv[2].split(","), [g for x in sys.argv[3].split(",") for g in sorted(glob.glob(x))]
    ex = [a for a in sys.argv[4:]]; kn = [a[6:] for a in ex if a.startswith("knobs=")]; w = next((a for a in ex if a.startswith("watch=")), "watch=5000")
    jobs, run = [], []
    for n, p in lists(fs):
        for s in sets:
            kk = (["a:2"] if s == "ii8" else []) + kn
            o = D / (f"{n}.{s}" + "".join("_" + x.replace(":", "").replace(",", "_") for x in kn) + ("" if w == "watch=5000" else "_" + w[6:]) + ".json")
            if not o.exists(): jobs.append((o, [sys.executable, "verify/xr_play.py", str(o), p, "set=" + CR[s], "dll=external/n64headless_xr/libn64.dll", w] + (["knobs=" + ",".join(kk)] if kk else [])))
    print("jobs", len(jobs), flush=True)
    while jobs or run:
        while jobs and len(run) < k:
            o, c = jobs.pop(0); run.append((o, subprocess.Popen(c, stdout=subprocess.DEVNULL, stderr=open(str(o)[:-5] + ".err", "w"))))
        time.sleep(1)
        for r in list(run):
            if r[1].poll() is not None:
                run.remove(r)
                if not r[0].exists(): print("FAILED", r[0].name, flush=True); continue
                j = json.loads(r[0].read_text())
                print(r[0].stem, {a: j[a] for a in ("derail", "flagword", "stars", "grounds", "alive", "end", "end_vi", "longest_after", "ntasks", "seconds")}, flush=True)
