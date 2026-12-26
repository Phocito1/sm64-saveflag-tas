"""S-13: makes scripts/de_guide2.py out of de_guide.py (de_mkguide.py). The walk now keeps only writes whose DATA already fits (de_eval3.cpp) and moves their address to the target.
kind 578: start 0x32D578, bytes 4 and 12 = 0, byte 20 not 0.   kind 570: start 0x32D570, bytes 12 and 20 = 0, byte 28 not 0."""
from pathlib import Path
R = Path(__file__).resolve().parent; t = (R / "de_guide.py").read_text(encoding="utf-8")
def sub(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a); t = t.replace(a, b)
sub('def evaluator():', '''def dewrites(E, ids, fbs, ends, th, lo=0x310000, hi=0x34B000, mx=60000):
    o = (C.c_uint32 * (8 * mx))(); n = E.d.de_writes((C.c_int * len(ids))(*ids), len(ids), b"".join(fbs), len(fbs), (C.c_uint32 * len(ends))(*ends), len(ends), 500, 30000, lo, hi, o, mx, th)
    return [tuple(o[8 * i:8 * i + 8]) for i in range(min(n, mx))]
def fit(x):
    """[target address] of the layouts this row fits"""
    v = x[7]
    if x[5] or x[4] != 32 or v == 0xFFFFFFFF: return []
    a, b, c, d = v >> 24, v >> 16 & 255, v >> 8 & 255, v & 255
    return ([0x32D578] if not a and not b and c else []) + ([0x32D570] if not b and not c and d else [])
def evaluator():''')
sub('SD = [json.loads(l) for l in open(O / f"seeds.{band}.jsonl") if l.endswith("\\n")]', 'SD = [json.loads(l) for g in glob.glob(str(OD / "seeds578.*.jsonl")) for l in open(g) if l.endswith("\\n")]')
sub('d=abs(s["addr"] - TG), n=0, best=1 << 30, near=0, gen=0)', 'd=abs(s["addr"] - s["tg"]), n=0, best=1 << 30, near=0, gen=0)')
sub('glob.glob(str(O / "pool.*.json")) + glob.glob(str(OD / "pool.*.json"))', 'glob.glob(str(OD / "fitpool.*.json"))')
sub('open(OD / f"pool.{seed}.json", "w")', 'open(OD / f"fitpool.{seed}.json", "w")')
sub('ev = writes(E, [i], fb, sorted(en), th, 0x328000, 0x332000)', 'ev = dewrites(E, [i], fb, sorted(en), th)')
sub('if x[5] or x[4] > 64: continue\n                c, r0, Pb, foc, strip = D[x[1]]; d = abs(x[3] - TG)', 'ft = fit(x); n["any write"] += 1\n                if not ft: continue\n                TT = min(ft, key=lambda v: abs(v - x[3])); c, r0, Pb, foc, strip = D[x[1]]; d = abs(x[3] - TT)')
sub('if d < 0x3000 and x[3] not in', 'if x[3] not in'); sub('if d < 0x4000 and (k, x[2], x[3]) not in known', 'if (k, x[2], x[3]) not in known')
sub('P.append(dict(cam=c, r0=r0,', 'P.append(dict(tg=TT, cam=c, r0=r0,')
sub('if x[3] in (0x32D570, 0x32D578) and x[4] == 32 and (x[1], hash(strip)) not in hit:', 'if d == 0 and (x[1], hash(strip)) not in hit:')
sub('mute = not r[3] >> 24 and not r[5] >> 24 and r[7] >> 24 and h[7] == 32', 'mute = not r[3] >> 24 and not r[5] >> 24 and r[7] >> 24 and h[7] == 32 and not h[8]')
sub('if len(q) >= 16: break', 'if len(q) >= 24: break')
sub('7e-4 if band == "ii8"', '2e-4 if band == "ii8"')
sub('P = [p for i, p in enumerate(P) if p["end"] not in BADEND and i % part[1] == part[0]]', 'P = sorted((p for p in P if p["end"] not in BADEND), key=lambda p: (p["end"], p["st"], p["addr"])); P = P[part[0] * len(P) // part[1]:(part[0] + 1) * len(P) // part[1]]; need = {(p["st"], p["end"]) for p in P}; PR = [(i, k, {e: q for e, q in en.items() if (k, e) in need}) for i, k, en in PR]; PR = [x for x in PR if x[2]]; print("part", part, "seeds", len(P), "pairs", len(need), flush=True)')
(R / "de_guide2.py").write_text(t, encoding="utf-8"); print("ok")
