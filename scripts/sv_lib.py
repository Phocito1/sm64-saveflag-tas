"""S-18: shared offline tools (no emulator)."""
import collections, ctypes as C, glob, json, os, pathlib, struct, sys, zlib
os.environ.setdefault("FAST_BLOCKS", "500")
import numpy as np
import fast_lib as L
ROOT = L.P.ROOT; D = ROOT / "runs/sv"; D.mkdir(exist_ok=True); CS = ROOT / "runs/cs"
def evaluator(dll="external/sv/sv_eval.dll"):
    E = L.Eval.__new__(L.Eval); L.P.DLL = dll; E.ev = L.P.Eval(); E.d = E.ev.d; E.ev.add(*L.P_first()); return E
def arr(v): return (C.c_uint32 * len(v))(*v)
def task(E, i, fb, end, most=500, limit=30000, mx=64):
    """writes of one task outside the audio heap: (address, length, count, skip, stop, data 32 bytes)"""
    o = (C.c_uint32 * (13 * mx))(); n = E.d.sv_task(i, fb, C.c_uint32(end), most, limit, o, mx)
    return [(*o[13 * k:13 * k + 5], struct.pack(">8I", *o[13 * k + 5:13 * k + 13])) for k in range(n)]
def sens(E, i, fb, end, k0, lo, hi, val, th=4):
    o = (C.c_uint32 * (10 * (hi - lo)))(); E.d.sv_sens(i, fb, C.c_uint32(end), 500, 30000, k0, lo, hi, val, o, th); return np.frombuffer(o, "<u4").reshape(-1, 10)
def scan(E, ids, fbs, ends, th=4, mode=0, mx=20000, limit=30000, most=500):
    o, t = (C.c_uint32 * (24 * mx))(), (C.c_uint64 * 8)()
    n = E.d.sv_scan((C.c_int * len(ids))(*ids), len(ids), b"".join(fbs), len(fbs), arr(ends), len(ends), most, limit, mode, o, mx, th, t)
    return [tuple(o[24 * k:24 * k + 24]) for k in range(min(n, mx))], list(t)
def cmsounds():
    """state counts, end counts, joint counts of the console model near console_run_3 (runs/cs/joint/cm0.*)"""
    S, X, J = collections.Counter(), collections.Counter(), collections.Counter()
    for g in glob.glob(str(CS / "joint/cm0.*.jsonl")) + glob.glob(str(D / "joint/cm0.*.jsonl")):
        for l in open(g):
            if l.endswith("\n"):
                for e, k, _ in json.loads(l)["s"]: S[k] += 1; X[e] += 1; J[k, e] += 1
    return S, X, J
def state(E, k):
    for q in (CS, D):
        if (q / "jstates" / f"{k}.z").exists(): return E.load((q / "jstates" / f"{k}.z").read_bytes())
    raise KeyError(k)
def rfpics(files=("runs/rf/cams.*.jsonl", "runs/rf/multi.*.jsonl")):
    """{pic: (fb, row)} of the drawn pictures of S-12 (long setup, family 0)"""
    out = {}
    for f in files:
        for g in sorted(glob.glob(str(ROOT / f))):
            for l in open(g):
                if l.endswith("\n"):
                    j = json.loads(l)
                    if j["pic"] not in out: out[j["pic"]] = (zlib.decompress(bytes.fromhex(j["fb"])), {k: v for k, v in j.items() if k != "fb"})
    return out
def full(x, a=160): return bytes(640 * a) + x + bytes(L.FBN - 640 * a - len(x))
def strips(files, step=1, a=160):
    """[(row, fb)] of the pictures of S-11 (short setup)"""
    for p in files:
        with open(p.replace(".jsonl", ".bin"), "rb") as b:
            for k, l in enumerate(open(p)):
                if k % step or not l.endswith("\n"): continue
                q = json.loads(l); b.seek(q[4]); yield q, full(zlib.decompress(b.read(q[5])), a)
def png(path, fb, a=0, b=240, z=1):
    import rsp_vk
    d = np.frombuffer(fb[640 * a:640 * b], ">u2").reshape(b - a, 320); d = np.repeat(np.repeat(d, z, 0), z, 1); rgb = np.stack([(d >> 11) * 255 // 31, (d >> 6 & 31) * 255 // 31, (d >> 1 & 31) * 255 // 31], -1).astype("u1"); rsp_vk.png(str(path), d.shape[1], d.shape[0], rgb.tobytes())
