"""Skeptic: counts from the stored logs and input files (no emulator).   python verify/cv_static.py"""
import glob, json, pathlib, re, struct
R = pathlib.Path(__file__).resolve().parents[1]
inp = lambda p: [int(v, 16) for v in json.load(open(p))["input"]]
# head 1.14
for h in ((1, 14), (1, 22), (3, 36)):
    r = {}
    for g in glob.glob(str(R / "runs/cs/heads.cm*.jsonl")):
        for l in open(g):
            j = json.loads(l)
            if (j["seed"], j["i"]) == h:
                r[int(re.search(r"cm(\d+)", g)[1])] = (j["ti"], j["lv"], j["snd"])
    print("head", h, "buffer 0 in", sum(v[0] == 0 for v in r.values()), "of", len(r), {k: v[0] for k, v in sorted(r.items())})
# run tables from the full logs
name = {"cand1": 1, "fast2": 3, "fast2r": 3, "fast2p": 4, "fast2q": 5, "fast3": 6}
T = {}
for p in sorted((R / "runs/cs/full").glob("*.txt")):
    n, s = p.stem.split(".", 1)
    if n not in name:
        continue
    t = p.read_text()
    m = re.match(r"cm_(\d+)(_stop5400)?$", s)
    f = re.findall(r"flags -> ([0-9a-f]{8})", t)[-1]
    if m:
        T.setdefault(name[n], {})[int(m[1])] = "C" if "credits -> True" in t else "F" if f != "00000000" else "-"
for n, d in sorted(T.items()):
    print("run", n, "works at", sum(v != "-" for v in d.values()), "of", len(d), dict(sorted(d.items())))
grid = (0, 100, 200, 300, 366, 450, 550, 650, 733, 850, 950, 1099, 1200, 1300, 1400)
for n in (3, 4, 5):
    print("even grid, run", n, sum(T[n].get(p, "?") in "CF" for p in grid), "of", sum(p in T[n] for p in grid), "missing", [p for p in grid if p not in T[n]])
print("union 3,4,5 fails at", [p for p in sorted(T[3]) if all(T[n].get(p, "-") == "-" for n in (3, 4, 5))])
# inputs a real pad cannot send: reserved bits 6 and 7, opposite d-pad directions, L+R+Start (pad resets itself)
for n in range(1, 7):
    e = inp(R / f"runs/console_run_{n}.json")
    b = [v >> 16 for v in e]
    print("run", n, "reserved bits", sum(bool(x & 0xC0) for x in b), "opposite d-pad", sum((x & 0xC00) == 0xC00 or (x & 0x300) == 0x300 for x in b), "L+R+Start", sum((x & 0x1030) == 0x1030 for x in b), "stick beyond 85", sum(max(abs((v >> 8 & 255 ^ 128) - 128), abs((v & 255 ^ 128) - 128)) > 85 for v in e))
raw = (R / "external/movies/us-1key-2016/Super Mario 64 (U) 1key.m64").read_bytes()
k = struct.unpack(f">{(len(raw) - 0x400) // 4}I", raw[0x400:len(raw) // 4 * 4])
u = inp(R / "runs/cs/us1key.json")
print("us1key.json", len(u), "m64", len(k), "equal over the shorter", list(k[:min(len(u), len(k))]) == u[:min(len(u), len(k))])
print(json.dumps({k: v for k, v in json.load(open(R / "runs/cs/us1key.json")).items() if k != "input"})[:300])
hits = [json.loads(l) for g in glob.glob(str(R / "runs/cs/hits.*.jsonl")) for l in open(g)]
print("hits", len(hits), "keys", list(hits[0])[:14])
