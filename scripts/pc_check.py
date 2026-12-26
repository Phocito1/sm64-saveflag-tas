"""S-20 step 2: does the pixel model give the write of the stored emulator plays? Compares every stored play whose picture is kept: list end + picture -> predicted copy against the logged first-task write.
    python scripts/pc_check.py"""
from pc_lib import *
P = {}
for g in ("runs/rf/cams.*.jsonl", "runs/rf/multi.*.jsonl", "runs/cs/cams.*.jsonl", "runs/rf/fplaces.*.jsonl", "runs/sr/places.*.jsonl"):
    for p in glob.glob(str(ROOT / g)):
        for l in open(p):
            if l.endswith("\n"):
                q = json.loads(l)
                if "fb" in q and q["pic"] not in P: P[q["pic"]] = zlib.decompress(bytes.fromhex(q["fb"]))
e = one(P["ef9bb79a"], 0, 0x1D1C18); print("console_run_3 ef9bb79a 0x1D1C18:", {k: hex(v) for k, v in e.items()}, "rows x bytes", shape(e["L"]), "places", {k: px(0x1D1C18, d) for k, d in (("command", 0x380), ("source", 0x362), ("length", 0x364))})
n, bad, H = collections.Counter(), [], collections.Counter()


def walk(o):
    """every dict in a stored record that looks like one play"""
    if isinstance(o, dict):
        if "wr" in o and "end" in o and "pic" in o: yield o
        for v in o.values(): yield from walk(v)
    elif isinstance(o, list):
        for v in o: yield from walk(v)


for d in ("cs", "sr", "sv", "rf", "fast"):
    for p in glob.glob(str(ROOT / f"runs/{d}/**/*.jsonl"), recursive=True):
        if os.path.getsize(p) > 60e6 or "pics." in p: continue
        for l in open(p):
            if not l.endswith("\n") or '"wr"' not in l: continue
            try: r = json.loads(l)
            except ValueError: continue
            for q in walk(r):
                E = q["end"]; E = int(E, 16) if isinstance(E, str) else E
                if not E: continue
                if q["pic"] not in P: n[d, "picture not kept"] += 1; continue
                m = one(P[q["pic"]], 0, E); w = [x for x in q["wr"] if x[3] == 0]
                if m is None:
                    n[d, "other handler"] += 1; continue
                a, b = shape(m["L"])
                if m["T"] >= 0x400000 and not w: n[d, "copy above 4 MB, nothing logged"] += 1; continue
                # wr = (address, bytes per row, count, task); plays only log writes outside the audio heap
                if w and any((x[0], x[1], x[2]) == (m["T"], b, a - 1) for x in w): n[d, "SAME"] += 1; H[q["pic"], hex(E), hex(m["T"]), hex(m["src"]), hex(m["L"]), a, b, q.get("flags")] += 1
                elif 0x1C1000 <= m["T"] < 0x201000 and not w: n[d, "copy inside the audio heap, not logged"] += 1
                else: n[d, "DIFFERENT"] += 1; bad.append((p[-30:], q["pic"], hex(E), {k: hex(v) for k, v in m.items()}, w[:3]))
print(*sorted(n.items()), sep="\n"); print("copies seen in play:"); print(*H.most_common(30), sep="\n"); print("different:", *bad[:10], sep="\n")
