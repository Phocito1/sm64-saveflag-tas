"""S-11, offline (no emulator): stored pictures x RSP states x list ends of their OWN audio buffer, any write that leaves gDebugLevelSelect non-zero.
    python scripts/ss_scan.py <set fast|sh> <states: rr|ii|sh> <most states> <seconds> <threads> [dense]     -> runs/ss/scan.<set>.<states>.json + hits in runs/ss/hits.jsonl"""
import collections, ctypes as C, glob, json, os, sys, time, zlib
os.environ["FAST_BLOCKS"] = "500"
import fast_lib as L
O = L.P.ROOT / "runs/ss"
def evaluator():
    E = L.Eval.__new__(L.Eval); L.P.DLL = "external/ss/ss_eval.dll"; E.ev = L.P.Eval(); E.d = E.ev.d; E.ev.add(*L.P_first()); return E
def cells(E, ids, fbs, ends, th=1, most=500, limit=30000, mx=2000):
    o, t = (C.c_uint32 * (28 * mx))(), (C.c_uint64 * 4)()
    n = E.d.ss_cells((C.c_int * len(ids))(*ids), len(ids), b"".join(fbs), len(fbs), (C.c_uint32 * len(ends))(*ends), len(ends), most, limit, o, mx, th, t)
    return [tuple(o[28 * j:28 * j + 28]) for j in range(min(n, mx))], list(t)
def hist(E):
    h, b = (C.c_uint32 * 0x20000)(), (C.c_uint32 * 256)(); E.d.ss_hist(h, b); return h, b
def near(h, a=0x32D588, w=0x1000): i = (a - 0x300000) >> 3; return sum(h[i - w // 8:i + w // 8]) / (w // 4), h[i]
def verdict(h):
    """'clean' if nothing between the task pointers and gResetTimer changes, and few blocks in code or data"""
    r = h[10:26]                                             # 0x32D570 ..
    return dict(end=hex(h[2]), stop=h[3], blocks=h[4], other=h[5], write=[hex(h[6]), h[7], h[8], h[9]], ptrs=any(r[0:4]), count_reset=[hex(r[4]), hex(r[5])], dbg=f"{r[7]:08x}", text=f"{r[10]:08x}", prof=f"{r[9]:08x}", raw=[f"{x:08x}" for x in r])
if __name__ == "__main__":
    kind, st, top, secs, th = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]); t0 = time.time(); E = evaluator()
    if st == "sh":
        import sh_lib as H; from sh_scan import merged, picture; S, X, _ = merged(); D = H.D
        ks = [(k, 1) for k in sorted(S, key=S.get, reverse=True)[:top]]; ends = {1: sorted(e for e in X if e > 0x1D4000)}
    else:
        J = L.joint() if st == "rr" else __import__("ac_scan").joint(); D = L.P.ROOT / ("runs/fast" if st == "rr" else "runs/ac"); B = L.buffers() if st == "rr" else None
        c, x = collections.Counter(), collections.Counter()
        for f, v in J.items():
            for k, p in v[0].items():
                if (0 in B[k]) if st == "rr" else v[3][k] == 0: c[k] += p
            for e, p in (v[1] if st == "rr" else v[1][0]).items():
                if e < 0x1D4000: x[e] += p
        ks, ends = [(k, 0) for k, _ in c.most_common(top)], {0: sorted(x)}
    if "dense" in sys.argv: ends = {b: list(range(min(v), max(v) + 1, 8)) for b, v in ends.items()}
    ids = [E.load((D / "jstates" / f"{k}.z").read_bytes()) for k, _ in ks]; b = ks[0][1]; ends = ends[b]
    print("states", len(ids), "ends", len(ends), hex(ends[0]), hex(ends[-1]), flush=True)
    seen, batch, tot, n, hits, out, say, stop = set(), [], [0] * 4, 0, 0, open(O / "hits.jsonl", "a"), 0, False
    def flush():
        global n, hits
        h, t = cells(E, ids, [zlib_(x) for x in batch], ends, th); n += len(batch)
        for i in range(4): tot[i] += t[i]
        for q in h: hits += 1; out.write(json.dumps(dict(src=kind, st=st, pic=batch[q[1]][0], state=ks[ids.index(q[0])][0], **verdict(q))) + "\n"); print("HIT", batch[q[1]][0], verdict(q), flush=True)
        out.flush(); batch.clear()
    def zlib_(x):
        if kind == "sh": return picture(x[1], x[2])
        with open(x[1].replace(".jsonl", ".bin"), "rb") as f: f.seek(x[2]["off"]); return zlib.decompress(f.read(x[2]["len"]))
    for p in sorted(glob.glob(str(L.P.ROOT / f"runs/{kind}/pics.*.jsonl"))):
        for l in open(p):
            if l.endswith("\n"):
                q = json.loads(l)
                if q["pic"] in seen: continue
                seen.add(q["pic"]); batch.append((q["pic"], p, q))
                if len(batch) == 64: flush()
            if time.time() - t0 > secs: stop = True; break
            if time.time() - say > 60: say = time.time(); print(round(say - t0), "pictures", n, "eval, normal ends, door writes, door pictures", tot, "hits", hits, "near", near(hist(E)[0]), flush=True)
        if stop: break
    if batch: flush()
    h, bk = hist(E); r = dict(pictures=n, eval=tot[0], ends=tot[1], door=tot[2], door_pictures=tot[3], hits=hits, near_per_place=near(h)[0], near_wide=near(h, 0x328000, 0x7000)[0], at=near(h)[1], banks={hex(i): v for i, v in enumerate(bk) if v and i < 0x40}, seconds=round(time.time() - t0))
    json.dump(r, open(O / f"scan.{kind}.{st}{top}.json", "w")); print("RESULT", r)
