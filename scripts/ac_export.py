import json, glob, pathlib
for g in sorted(glob.glob("runs/ac/hits.*.jsonl")):
    for i, l in enumerate(open(g)):
        f = pathlib.Path(f"runs/ac/po/h{g.split('.')[-2]}_{i}.json")
        if l.endswith("\n") and not f.exists():
            f.write_text(json.dumps({k: v for k, v in json.loads(l).items()})); print(f)
