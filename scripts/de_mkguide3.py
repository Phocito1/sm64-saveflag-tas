"""S-13: makes scripts/de_guide3.py out of de_guide.py. Two goals in one walk: the address of the write (d) and how dark the deciding data bytes are (D = value of the sAudioEnabled byte + value of the gResetTimer byte,
0 = fits; +40 if the debug byte would stay 0). Starts from all of S-11's stored seeds and pools. Visits are spread over list ends."""
from pathlib import Path
R = Path(__file__).resolve().parent; t = (R / "de_guide.py").read_text(encoding="utf-8")
def sub(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a); t = t.replace(a, b)
sub('def evaluator():', '''def dewrites(E, ids, fbs, ends, th, lo=0x328000, hi=0x332000, mx=60000):
    o = (C.c_uint32 * (8 * mx))(); n = E.d.de_writes((C.c_int * len(ids))(*ids), len(ids), b"".join(fbs), len(fbs), (C.c_uint32 * len(ends))(*ends), len(ends), 500, 30000, lo, hi, o, mx, th)
    return [tuple(o[8 * i:8 * i + 8]) for i in range(min(n, mx))]
def dark(x):
    """(D, target address) of the better layout"""
    v = x[7]
    if v == 0xFFFFFFFF: return 512, 0x32D578
    a, b, c, d = v >> 24, v >> 16 & 255, v >> 8 & 255, v & 255
    return min((a + b + 40 * (not c), 0x32D578), (b + c + 40 * (not d) + 12, 0x32D570))
def evaluator():''')
sub('glob.glob(str(O / "pool.*.json")) + glob.glob(str(OD / "pool.*.json"))', 'glob.glob(str(O / "pool.*.json")) + glob.glob(str(OD / "pool.*.json")) + glob.glob(str(OD / "dpool.*.json"))')
sub('open(OD / f"pool.{seed}.json", "w")', 'open(OD / f"dpool.{seed}.json", "w")')
sub('ev = writes(E, [i], fb, sorted(en), th, 0x328000, 0x332000)', 'ev = dewrites(E, [i], fb, sorted(en), th)')
sub('c, r0, Pb, foc, strip = D[x[1]]; d = abs(x[3] - TG)', 'DK, TT = dark(x); c, r0, Pb, foc, strip = D[x[1]]; d = abs(x[3] - TT); n["dark"] += DK < 13; n["dark < 0x400"] += DK < 13 and d < 0x400; best[0] = min(best[0], (d // 8 + DK, hex(d), DK, hex(x[2])))')
sub('and (k, x[2], x[3]) not in known and x[2] not in BADEND: known.add((k, x[2], x[3])); P.append(dict(', 'and (k, x[2], x[3], DK // 8) not in known and x[2] not in BADEND: known.add((k, x[2], x[3], DK // 8)); P.append(dict(D=DK, ')
sub('known = set(), set(), {(p["st"], p["end"], p["addr"]) for p in P}', 'known = set(), set(), set(); best = [(1 << 30,)]; vis = collections.Counter(); SHARP = "DE_SHARP" in os.environ')
sub('def score(p): return 1 / (1 + 4 * found[p["end"]]) *', 'def score(p): return ((1 + p.get("D", 160) / 24) ** -1.5 / (1 + vis[p["end"]] / 300) ** .5 if not SHARP else (1 + max(0, p.get("D", 160) - 12) / 8) ** -2 * 100 / (100 + p["d"])) *')
sub('p = P[min(len(P) - 1, int(rng.expovariate(1 / 6)))]', 'p = P[min(len(P) - 1, int(rng.expovariate(1 / (40 if SHARP else 10))))]; vis[p["end"]] += 16')
sub('"pool", len(P)', '"best", best[0], "pool", len(P)')
sub('"%.4f" % q["w"]) for q in P[:4]', '"%.4f" % q["w"], q.get("D"), hex(q["end"])) for q in P[:4]')
sub('mute = not r[3] >> 24 and not r[5] >> 24 and r[7] >> 24 and h[7] == 32', 'mute = not r[3] >> 24 and not r[5] >> 24 and r[7] >> 24 and h[7] == 32 and not h[8]')
sub('7e-4 if band == "ii8"', 'float(os.environ.get("DE_LIM", "1e-4")) if band == "ii8"')
sub('P = list(P.values()); print("seeds"', 'P = [p for p in P.values() if "DE_FOCUS" not in os.environ or ((os.environ["DE_FAM"] in ("any", hex(p["end"])) and p.get("D", 999) in (0, 12) and p["d"] <= 0x400) if "DE_FAM" in os.environ else p.get("D", 999) <= 30 and p["d"] <= 0xA0)]; print("seeds"')
sub('if d < 0x4000 and (k', 'if d < (0x4000 if "DE_FOCUS" not in os.environ else 0x200) and ("DE_FOCUS" not in os.environ or DK < 60 and ("DE_FAM" not in os.environ or DK in (0, 12))) and (k')
sub('P = [p for i, p in enumerate(P) if p["end"] not in BADEND and i % part[1] == part[0]]', 'P = [p for i, p in enumerate(P) if p["end"] not in BADEND and i % part[1] == part[0]]; ne = {p["end"] for p in P} if "DE_FOCUS" in os.environ and os.environ.get("DE_FAM") != "any" else None; PR = [(i, k, {e: q for e, q in en.items() if ne is None or e in ne}) for i, k, en in PR]; PR = [x for x in PR if x[2]]; print("start pool", len(P), "ends", len(ne or ()), "pairs", sum(len(x[2]) for x in PR), flush=True)')
sub('if dd > 70: continue', 'if dd > (70 if "DE_FAM" not in os.environ else rng.choice((70, 150, 300))): continue')
sub('c = mutate(rng, p["cam"], p["r0"], BASE)', 'c = mutate(rng, p["cam"], p["r0"], BASE)\n                for _ in range(rng.choice((0, 0, 1, 2)) if "DE_FAM" in os.environ else 0): c = mutate(rng, *c, BASE)')
sub('if len(q) >= 16: break', 'if len(q) >= 96: break')
sub('for _ in range(60):', 'for _ in range(320):')
(R / "de_guide3.py").write_text(t, encoding="utf-8"); print("ok")
