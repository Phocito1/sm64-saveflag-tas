"""S-13: makes scripts/de_steer.py out of S-11's scripts/ss_steer.py (which stays as it is). Places come from runs/de/live.g*.jsonl (de_guide2.py), a list end counts as clean when the 32 bytes at 0x32D578 / 0x32D570
switch audio off, keep the reset timer 0 and set the debug byte. All output goes to runs/de, S-11's folder is only read."""
from pathlib import Path
R = Path(__file__).resolve().parent; t = (R / "ss_steer.py").read_text(encoding="utf-8")
def sub(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a); t = t.replace(a, b)
sub('"""S-11: play the places', '"""S-13 copy made by de_mksteer.py, see there. S-11: play the places')
sub('O, BAND = SS.O, "rr" if MODE == "rr" else "ii8"', 'O, BAND = SS.O, "rr" if MODE == "rr" else "ii8"; OD = O.parent / "de"; (OD / "jstates").mkdir(exist_ok=True)\nbs_js = lambda k: next((p for p in (O / "jstates" / f"{k}.z", OD / "jstates" / f"{k}.z") if p.exists()), OD / "jstates" / f"{k}.z")')
sub('for g in glob.glob(str(O / "j8.*.jsonl")) + glob.glob(str(O / "st8.*.jsonl")):', 'for g in glob.glob(str(O / "j8.*.jsonl")) + glob.glob(str(O / "st8.*.jsonl")) + glob.glob(str(OD / "st8.*.jsonl")):')
sub('for g in glob.glob(str(O / "live.*.jsonl")):', 'for g in glob.glob(str(OD / "live.*.jsonl")):')
i = t.index('    runs = collections.defaultdict'); j = t.index('def pot(j)'); s = t[i:j].replace('str(O / "st.*.jsonl")', 'str(OD / "st.*.jsonl")').replace('str(O / "hits.*.jsonl")', 'str(OD / "hits.*.jsonl")'); t = t[:i] + s + t[j:]
sub('for g in glob.glob(str(O / "st.*.jsonl")):', 'for g in glob.glob(str(O / "st.*.jsonl")) + glob.glob(str(OD / "st.*.jsonl")):')
sub('open(O / f"hits.{seed}.jsonl", "a")', 'open(OD / f"hits.{seed}.jsonl", "a")')
sub('def clean(h): z = SS.verdict(h); return not z["ptrs"] and not int(z["count_reset"][1], 16) >> 24', 'def clean(h): r = h[10:26]; return h[6] in (0x32D570, 0x32D578) and h[7] == 32 and not h[8] and not r[3] >> 24 and not r[5] >> 24 and bool(r[7] >> 24)')
sub('((D if BAND == "rr" else O) / "jstates" / f"{q}.z")', '(D / "jstates" / f"{q}.z" if BAND == "rr" else bs_js(q))')
sub('f = O / "jstates" / f"{k}.z"', 'f = bs_js(k)')
sub('with open(O / (f"st8.', 'with open(OD / (f"st8.')
sub('open(O / f"st.{seed}.jsonl", "a")', 'open(OD / f"st.{seed}.jsonl", "a")')
sub('m.rdram(0x32D580, 0x30).hex()', 'm.rdram(0x32D560, 0x50).hex()')
(R / "de_steer.py").write_text(t, encoding="utf-8"); print("ok")
