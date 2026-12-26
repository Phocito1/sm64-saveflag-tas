"""S-19: shared parts. Offline model of the first derailed sound task (scripts/de_eval3.cpp, read only) with the RSP states and list ends that the cs track recorded in the console model cm (runs/cs/joint/cm*.jsonl, runs/cs/jstates).
Targets: A = the plain debug byte (32 bytes at 0x32D588 with byte 4 not 0, or 8 bytes there), M = the mute-and-select write (32 bytes at 0x32D578 with byte 4 = 0, byte 12 = 0, byte 20 not 0)."""
import collections, ctypes as C, glob, json, os, sys, zlib
os.environ["FAST_BLOCKS"] = "500"
import fast_lib as L
ROOT = L.P.ROOT; D, CS = ROOT / "runs/sr", ROOT / "runs/cs"
ROW0, ROW1 = 158, 200
TA, TM = 0x32D588, 0x32D578


def evaluator():
    L.P.DLL = "external/ss_de/de_eval3.dll"; E = L.Eval.__new__(L.Eval); E.ev = L.P.Eval(); E.d = E.ev.d; E.ev.add(*L.P_first()); return E


def writes(E, ids, fbs, ends, th=1, lo=0x328000, hi=0x334000, mx=60000):
    """[(state id, picture, list end, address, row length, count, skip, bytes 4 12 20 28)]"""
    o = (C.c_uint32 * (8 * mx))(); n = E.d.de_writes((C.c_int * len(ids))(*ids), len(ids), b"".join(fbs), len(fbs), (C.c_uint32 * len(ends))(*ends), len(ends), 500, 30000, lo, hi, o, mx, th)
    return [tuple(o[8 * i:8 * i + 8]) for i in range(min(n, mx))]


def full(s): return bytes(640 * ROW0) + s + bytes(L.FBN - 640 * ROW0 - len(s))


def fits(x):
    """list of (target name, address distance) this write's data would serve if it lay there"""
    v, ln = x[7], x[4]
    if x[5] or ln > 64: return []
    a, b, c, d = v >> 24, v >> 16 & 255, v >> 8 & 255, v & 255
    if ln < 32: return [("A", x[3] - TA)] if ln == 8 else []
    r = []
    if a: r.append(("A", x[3] - TA))
    if not a and b: r.append(("a", x[3] - (TA - 8)))              # 0x32D580: gResetTimer = byte 4 must be 0, debug = byte 12
    if not a and not b and c: r.append(("M", x[3] - TM))
    return r


def pairs(E, states=30, lim=0.0, dirs=("cm0",), keep=None):
    """[(id, state name, {end: weight})] from the cs records in cm; weight = P(state) P(end), or the share of the pair itself when that is larger"""
    S, X, SX, n = collections.Counter(), collections.Counter(), collections.Counter(), 0
    for s in dirs:
        for g in glob.glob(str(CS / f"joint/{s}.*.jsonl")) + glob.glob(str(D / f"joint/{s}.*.jsonl")):
            for l in open(g):
                if l.endswith("\n"):
                    for e, k, *_ in json.loads(l)["s"]:
                        if e < 0x1D4000: S[k] += 1; X[e] += 1; SX[k, e] += 1; n += 1
    out = []
    for k, v in S.most_common(states):
        en = {e: max(p * v / n / n, SX[k, e] / n) for e, p in X.items()}; en = {e: w for e, w in en.items() if w >= lim}
        f = next(p for p in (CS / "jstates" / f"{k}.z", D / "jstates" / f"{k}.z") if p.exists())
        if en: out.append((E.load(f.read_bytes()), k, en))
    return out, S, X, SX, n
