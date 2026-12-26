"""Skeptic review: one line per finished job of verify/xr_play.py."""
import glob, json, sys
for f in sorted(glob.glob("runs/xr_review/*.json"), key=lambda f: __import__("os").path.getmtime(f)):
    j = json.load(open(f))
    if len(sys.argv) > 1 and not any(j["name"].startswith(a) for a in sys.argv[1:]): continue
    t = j["tasks"][0]["first"][0] if j["tasks"] else None
    print(f"{j['name']:14} last {j['LAST_INPUT_VI']} star {j['GRAND_STAR_VI']} cred {j['CREDITS_VI']} derail {j['derail']} flags {j['flagword']} st {j['stars']} grounds {j['grounds']} snd {j['sound']} end '{j['end']}' {j['end_vi']} still {j['still']} longest {j['longest_after']} first long {t} save writes {j['save_dma'][:1]}")
