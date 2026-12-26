"""Combine the H-0005 logs: extreme pans, farthest objects, and how close anything came to the bad pan.

    python scripts/far_summary.py            # reads runs/far_natural_headset.json and runs/far_seeds_*.jsonl
"""
import collections
import glob
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
runs = [json.loads((ROOT / "runs/far_natural_headset.json").read_text()) | {"forced_level": "power-on"}]
for f in sorted(glob.glob(str(ROOT / "runs/far_seeds_*.jsonl"))):
    runs += [json.loads(line) for line in open(f)]

for title, pick in (("input only", lambda r: r["forced_level"] in ("power-on", 0)),
                    ("forced level entry (research only)", lambda r: r["forced_level"] not in ("power-on", 0))):
    sel = [r for r in runs if pick(r)]
    frames = collections.Counter()
    far, pos, xmin, xmax, zmin = {}, {}, (0, ""), (0, ""), None
    for r in sel:
        for k, v in r["frames_per_level_area"].items():
            frames[k.split("/")[0]] += v
        for k, (d, x, z, vi) in r["farthest_objects"]:
            if d > far.get(k, (0,))[0]:
                far[k] = (d, x, z, r["seed"], vi)
            xmin, xmax = min(xmin, (x, k)), max(xmax, (x, k))
        for k, v in r["largest_coordinates"]:
            pos[k] = max(pos.get(k, 0), v)
    lows = [(v, str(r["forced_level"]), r["seed"], vi, k) for r in sel for v, vi, k in r["lowest_by_source"]
            if " sfx " in k and "global" not in k]
    highs = [(v, str(r["forced_level"]), r["seed"], vi, k) for r in sel for v, vi, k in r["highest_by_source"]
             if " sfx " in k and "global" not in k]
    print(f"# {title}: {len(sel)} runs, seeds {sorted({r['seed'] for r in sel})}, sound modes {sorted({r['sound_mode'] for r in sel})}")
    print(f"  game frames per level {dict(frames)} total {sum(frames.values())}")
    print(f"  note calls {sum(r['calls'] for r in sel)}, with headset effect {sum(r['headset_effect_calls'] for r in sel)}, "
          f"NaN {sum(len(r['nan']) for r in sel)}, out of range {sum(len(r['bad']) for r in sel)}, "
          f"runs not finished {[r['end'] for r in sel if r['end'] != 'ok']}")
    print("  any pan: min", min(r["min_pan"] for r in sel), " max", max(r["max_pan"] for r in sel))
    print("  odd pointers", {k for r in sel for k in r["odd_pointers"]} and "only " + str({k.split(' vi ')[1] for r in sel for k in r['odd_pointers']}) + " (vi)")
    print("  object sounds, lowest", *sorted(lows)[:6], sep="\n    ")
    print("  object sounds, highest", *sorted(highs, reverse=True)[:4], sep="\n    ")
    print("  farthest", *sorted(((v[0], k, v[1:]) for k, v in far.items()), reverse=True)[:12], sep="\n    ")
    print("  among those, lowest and highest camera x", xmin, xmax)
    print("  largest coordinates", *sorted(((v, k) for k, v in pos.items()), reverse=True)[:8], sep="\n    ")
