"""Summarise runs/mov_vc_triggers_*.jsonl: distinct triggers, sorted by first bad video frame.

    python search/mov_vc_report.py [n lines] [save]
"save" also stores the distinct list (with full input tails) in runs/mov_vc_trigger_list.json and three example movies
(earliest, fewest-note index -1, one that keeps running) as runs/mov_trig_*.json for search/mov_verify.py.
pan index = (s8)(pan * 10) of the lowest pan.
"""
import collections
import json
import sys
from mov_common import *
import m64lib

BASE, SHIFT = 2190, 59
rows = []
for f in sorted((ROOT / "runs").glob("mov_vc_triggers_*.jsonl")):
    rows += [json.loads(s) for s in f.read_text().splitlines()]
hits = [r for r in rows if r["bad"]]
seen, uniq = set(), []
for r in sorted(hits, key=lambda r: (r["first_bad"][1], r["bad"])):
    r["idx"] = sorted({int(p * 10) for p in r["pans"]})
    key = (r["first_bad"][1], tuple(r["pans"]), r["bad"], r["longs"], r["stopped"])
    if key not in seen:
        seen.add(key)
        uniq.append(r)
print("tries", len(rows), "with a bad note", len(hits), "distinct", len(uniq))
print("first bad vi", collections.Counter(r["first_bad"][1] for r in uniq))
one = [r for r in uniq if r["idx"] == [-1]]
print("only pan index -1:", len(one), "| fewest bad notes", min((r["bad"] for r in one), default=None),
      "| game still running after 12 more frames:", sum(not r["stopped"] for r in uniq), "of", len(uniq))


def line(r):
    pl = r["plan"]
    return (f"vi {r['first_bad'][1]} poll {r['first_bad'][0]} p {pl['p']} V {pl['v']:.0f} yaw {pl['yaw1']} -> {pl['yaw2']} bad {r['bad']} "
            f"pans {r['pans'][:4]} long {r['longs']} {'stopped' if r['stopped'] else 'running'}")


n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
for title, l in (("earliest", uniq), ("index -1 only, fewest notes", sorted(one, key=lambda r: r["bad"])),
                 ("still running", [r for r in uniq if not r["stopped"] and r["longs"]])):
    print("--", title)
    for r in l[:n]:
        print("  ", line(r))
if len(sys.argv) > 2:
    head = m64lib.headset()[:BASE + SHIFT]
    (ROOT / "runs/mov_vc_trigger_list.json").write_text(json.dumps(
        {"prefix": "m64lib.headset()[:2249] (movie poll 2190)", "unit": "one u32 per poll", "triggers":
         [{k: r[k] for k in ("first_bad", "leg2", "bad", "pans", "idx", "longs", "stopped", "tail")} for r in uniq]}))
    alive = [r for r in uniq if not r["stopped"] and r["longs"]]
    for name, l in (("early", uniq), ("idx1", sorted(one, key=lambda r: (r["bad"], r["first_bad"][1]))), ("alive", alive)):
        if l:
            e = head + [int(v, 16) for v in l[0]["tail"]]
            (ROOT / f"runs/mov_trig_{name}.json").write_text(json.dumps(
                {"rom_sha1": "9bef1128717f958171a4afac3ed78ee2bb4e86ce", "start": "power-on, blank EEPROM",
                 "unit": "one u32 per controller poll: buttons<<16 | x<<8 | y", "polls": len(e),
                 "note": "US 1 Key movie (rcombs) with headset menu, changed from movie poll 2191 on, H-0002, input only",
                 "input": [f"{v:08x}" for v in e]}))
            print("saved", name, line(l[0]))
