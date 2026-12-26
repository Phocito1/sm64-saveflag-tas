"""S-17: read the logs in runs/cs/full, print the table of settings, and store the finished files as runs/console_run_<n>.json with timing and table.  python scripts/cs_table.py [store]"""
import hashlib, json, pathlib, sys
D = pathlib.Path("runs/cs/full"); RUNS = {1: ("cand1", ["cand1"], "cand1st"), 2: ("fast1", ["fast1"], None), 3: ("fast2", ["fast2", "fast2r"], "fast2st"), 4: ("fast2p", ["fast2p"], "fast2pst"), 5: ("fast2q", ["fast2q"], "fast2qst"), 6: ("fast3", ["fast3"], "fast3st")}; ALL = {}
def read(p):
    L = p.read_text().splitlines(); g = lambda w: next((l for l in L if w in l), None); v = lambda l: int(l.split()[1]) if l else None
    if not L[-1].endswith("END"): return None
    fl = [l.split("flags -> ")[1] for l in L if "flags -> " in l and "ffffffff" not in l][-1]; st = v(g("star -> True")); a = v(g("LAST INPUT")); cr = v(g("credits -> True"))
    part = "stop" in p.name; stop = g("STOPPED")
    r = dict(flags=fl, last_input_vi=a, grand_star_vi=st, credits_vi=cr) if not part else dict(flags=fl, watched_to_vi=v(L[-1]))
    r["result"] = "credits" if cr else ("flags written" if int(fl, 16) and part else "no write") + (", game stops" if stop else "")
    if any("undefined RSP" in l for l in L): r["undefined_rsp_words"] = True
    return r
for n, (f, names, ctl) in RUNS.items():
    T = {}
    for m in names:
        for p in sorted(D.glob(m + ".*.txt")):
            r = read(p)
            if r: ALL.setdefault(p.name[len(m) + 1:-4].replace("_stop5400", ""), {}).setdefault(n, r); T[p.name[len(m) + 1:-4].replace("_", " ") + (" (repeat)" if m != names[0] else "")] = r
    print(f"\nconsole_run_{n} ({f})"); [print("  ", k, r) for k, r in T.items()]
    if ctl: C = {p.name[len(ctl) + 1:-4]: read(p) for p in D.glob(ctl + ".*.txt")}; print("   stereo control", C)
    if len(sys.argv) > 1 and any(r["result"] == "credits" for r in T.values()):
        j = json.load(open(f"runs/cs/{f}.json")); j["timing_method"] = "video frames (VI) from power-on to the frame of the last controller input, about 60 per second, headless ares with the settings of S-16"; j["settings_table"] = T
        if ctl: j["stereo_control"] = C
        o = pathlib.Path(f"runs/console_run_{n}.json"); o.write_text(json.dumps(j)); print("   stored", o, hashlib.sha1(json.dumps(j["input"]).encode()).hexdigest(), "(SHA-1 of the input list)")
import re
def key(s): w = s.split("_"); return (["cm", "cmg", "con28", "con12", "ii8", "ii"].index(w[0]), len(w) > 2, w[2:] , (int(w[1]) if len(w) > 1 else 0))
best = {}
for s, c in ALL.items():
    s = s if "_" in s else s + "_0"
    for n, r in c.items(): o = best.setdefault(s, {}).get(n); best[s][n] = r if not o or r["result"] == "credits" else o
print("\n| Setting | Run 1 | Run 2 | Run 3 | Run 4 | Run 5 | Run 6 |\n|---|---|---|---|---|---|---|")
for s in sorted(best, key=key):
    w = s.split("_"); nm = w[0] + (" " + w[1] if w[0] in ("cm", "cmg") else "") + (", knobs " + " ".join(x[0] + ":" + x[1:] for x in w[2:]) if len(w) > 2 else "")
    print("| " + nm + " | " + " | ".join({"credits": "**credits**", "flags written": "flags"}.get(best[s][n]["result"], best[s][n]["result"].replace("no write, game stops", "stops")) if n in best[s] else "" for n in range(1, 7)) + " |")