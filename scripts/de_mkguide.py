"""S-13: makes scripts/de_guide.py out of S-11's scripts/ss_guide.py (which stays as it is). Changes: target 0x32D578 / 0x32D570 instead of 0x32D588, a place counts only if the 32 bytes clear sAudioEnabled (0x32D57C),
leave gResetTimer (0x32D584) 0 and set the debug byte (0x32D58C); output to runs/de; all writes at the two addresses are logged with their data (runs/de/near578.<seed>.jsonl)."""
from pathlib import Path
R = Path(__file__).resolve().parent; t = (R / "ss_guide.py").read_text(encoding="utf-8")
def sub(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a); t = t.replace(a, b)
sub('"""S-11, guided search.', '"""S-13 copy made by de_mkguide.py, see there. S-11, guided search.')
sub('A, B, TG = 160, 208, 0x32D588', 'A, B, TG = 160, 208, 0x32D578; OD = O.parent / "de"')
sub('for g in glob.glob(str(O / "pool.*.json")):', 'for g in glob.glob(str(O / "pool.*.json")) + glob.glob(str(OD / "pool.*.json")):')
sub('out = open(O / f"live.g{seed}.jsonl", "a"); binf, idx = open(O / f"strips.{sn}.bin", "ab"), open(O / f"strips.{sn}.jsonl", "a")', 'out = open(OD / f"live.g{seed}.jsonl", "a"); nf = open(OD / f"near578.{seed}.jsonl", "a"); nseen = set(); binf, idx = open(OD / f"strips.{sn}.bin", "ab"), open(OD / f"strips.{sn}.jsonl", "a")')
sub('open(O / f"pool.{seed}.json", "w")', 'open(OD / f"pool.{seed}.json", "w")')
sub('if (x[3] <= 0x32D58C < x[3] + x[4]) and (x[1], hash(strip)) not in hit:', 'if x[3] in (0x32D570, 0x32D578) and x[4] == 32 and (x[1], hash(strip)) not in hit:')
sub('if z["ptrs"]: continue', 'if h6 not in (0x32D570, 0x32D578): continue\n                        r = h[10:26]; key = (h2, h6, tuple(r)); mute = not r[3] >> 24 and not r[5] >> 24 and r[7] >> 24 and h[7] == 32; n["at the address"] += 1\n                        if key not in nseen: nseen.add(key); nf.write(json.dumps(dict(end=hex(h2), a=hex(h6), raw=z["raw"], mute=bool(mute), st=[name[g[0]] for g in hs if (g[2], g[6]) == (h2, h6)][:6])) + "\\n"); nf.flush(); n["different data"] += 1; n["audio byte 0"] += not r[3] >> 24; n["reset 0"] += not r[5] >> 24\n                        if not mute: continue')
sub('reset = int(z["count_reset"][1], 16) >> 24;', 'reset = 0;')
sub('"external/ss/ss_eval2.dll"', '"external/ss_de/de_eval3.dll"')
(R / "de_guide.py").write_text(t, encoding="utf-8"); print("ok")
