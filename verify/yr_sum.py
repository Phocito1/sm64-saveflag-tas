"""Skeptic review: one line per finished job of verify/yr_play.py. python verify/yr_sum.py [name part]"""
import glob, json, os, sys
for f in sorted(glob.glob("runs/yr_review/*.json"), key=os.path.getmtime):
    j = json.load(open(f))
    if len(sys.argv) > 1 and sys.argv[1] not in j["name"]: continue
    print(f"{j['name']:18} {j['setting']:4}{os.path.basename(os.path.dirname(j['core']))[-2:]} kn {j['knobs']} last {j['LAST_INPUT_VI']} star {j['GRAND_STAR_VI']} cred {j['CREDITS_VI']} derail {j['derail']} end1 {[t[1] for t in j['tasks'][:3]]} select {j['select_vi']} lvl25 {j['level25_vi']} dbg {j['dbg'][-1:]} flags {j['flagword']} st {j['stars']} snd {j['sound']} w {j['writes'][:1]} sw {j['save_writes'][:1]} '{j['end']}' {j['end_vi']} alive {j['alive']} longest {j['longest_after']} dig {j['digest']} {j['seconds']}s", {k: v for k, v in j.get('ai', {}).items() if k != 'first'} or "")
