import glob, json
out = []
for f in glob.glob(r"C:\data\N64\runs\su\chain*.json"):
    for i, q in enumerate(json.load(open(f))):
        out.append((q["yaw"], f.split("\\")[-1], i, q["launch"], q["land"], q["done"], round(q["last"]), [round(a, 2) for a in q["end"]], len(q["input"])))
out.sort()
print(len(out), "yaw spread", [o[0] for o in out][::12])
for o in out:
    if -700 < o[0] < 100: print(o)
