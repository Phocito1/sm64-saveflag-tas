"""S-20 step 2: the pixel model on every stored picture at every list end. Offline.
    python scripts/pc_all.py <source ss|fast|rf> <threads>   -> runs/pc/ev.<source>.npy (rows: picture number, E, T, src, L, handler, w0, w1), runs/pc/names.<source>.json"""
import time
from concurrent.futures import ThreadPoolExecutor
from pc_lib import *
src, th = sys.argv[1], int(sys.argv[2]); t0 = time.time(); names, evs, H, rows, skipped = [], [], np.zeros(4096, "<u8"), 0, collections.Counter(); seen = set()


def gen():
    if src == "ss":
        for p in sorted(glob.glob(str(ROOT / "runs/ss/strips.*.jsonl"))):
            b = open(p.replace(".jsonl", ".bin"), "rb")
            for l in open(p):
                if not l.endswith("\n"): continue
                q = json.loads(l)
                if q[0] in seen: continue
                seen.add(q[0]); b.seek(q[4]); yield (q[0], os.path.basename(p), q[1], q[2], q[3]), b.read(q[5]), 160
    elif src == "fast":
        for p in sorted(glob.glob(str(ROOT / "runs/fast/pics.*.jsonl"))):
            b = open(p.replace(".jsonl", ".bin"), "rb")
            for l in open(p):
                if not l.endswith("\n"): continue
                q = json.loads(l)
                if q["pic"] in seen: continue
                seen.add(q["pic"]); b.seek(q["off"]); yield (q["pic"], os.path.basename(p), q["fam"], q["r0"], q["cam"]), b.read(q["len"]), None
    else:
        for g in ("runs/rf/cams.*.jsonl", "runs/rf/multi.*.jsonl", "runs/cs/cams.*.jsonl", "runs/rf/fplaces.*.jsonl", "runs/ss/pics.*.jsonl"):
            for p in sorted(glob.glob(str(ROOT / g))):
                for l in open(p):
                    if not l.endswith("\n"): continue
                    q = json.loads(l)
                    if q["pic"] in seen or "fb" not in q: continue
                    seen.add(q["pic"]); yield (q["pic"], os.path.basename(p), q.get("fam"), q["r0"], q["cam"]), bytes.fromhex(q["fb"]), None


pool = ThreadPoolExecutor(th)
def dec(j):
    try: return zlib.decompress(j[1])
    except Exception: return b""
def flush(js):
    global rows
    D_ = list(pool.map(dec, js)); by = collections.defaultdict(list)
    for j, s in zip(js, D_):
        a = 160 if j[2] is not None else 0
        if len(s) < 640 * 12: skipped["short"] += 1; continue
        by[a, len(s)].append((j, s))
    for (a, n), v in by.items():
        k0 = len(names); names.extend([*j[0], n] for j, _ in v); e, h, r = scan([s for _, s in v], a, threads=th); e[:, 0] += k0; evs.append(e); H[:] += h; rows += r; skipped[a, n] += len(v)
js = []; say = time.time()
for x in gen():
    js.append(x)
    if len(js) >= 2000: flush(js); js = []
    if time.time() - say > 30: say = time.time(); print(round(say - t0), "pictures", len(names), "rows", rows, "copies", sum(map(len, evs)), flush=True)
if js: flush(js)
e = np.concatenate(evs); np.save(D / f"ev.{src}.npy", e); json.dump(names, open(D / f"names.{src}.json", "w")); np.save(D / f"hist.{src}.npy", H)
print("RESULT", src, "pictures", len(names), "rows", rows, "copies", len(e), "skipped/kinds", dict(skipped), "seconds", round(time.time() - t0))
