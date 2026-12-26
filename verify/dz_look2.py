import json,glob,collections
D="runs/de/"; rows=collections.defaultdict(set); near=collections.Counter()
for g in glob.glob(D+"near578.*.jsonl"):
    for l in open(g):
        try: j=json.loads(l)
        except Exception: continue
        rows[j["a"]].add(tuple(j["raw"]) if isinstance(j["raw"],list) else j["raw"])
print({k:len(v) for k,v in sorted(rows.items(),key=lambda q:-len(q[1]))[:8]})
allr=set(); f=0; mn=collections.Counter()
for a,v in rows.items():
    for r in v:
        b=bytes.fromhex("".join(r)); mn[(b[4]==0,b[12]==0,b[20]!=0)]+=1
print("first 32 bytes, audio0/reset0/debug!=0:",mn.most_common(8), "distinct", sum(map(len,rows.values())), "distinct first 32 bytes", len({"".join(r)[:64] for v in rows.values() for r in v}))
import pathlib
s=pathlib.Path("runs/su/prefix_best.json"); 
o=json.load(open(D+"stop8.21930134.0.pkl".replace("stop8.21930134.0.pkl","direct1_4900.json"))) if pathlib.Path(D+"direct1_4900.json").exists() else None
for g in ("eval","scr","evchk"):
    for f in glob.glob(D+g+"*"): print(f)
r=[json.loads(l) for l in open(D+"s07m.jsonl")]
print("s07m derailed+block", sum(bool(x["on"]) and x["block"] for x in r), "alive kinds", collections.Counter(x["r"] for x in r if x["on"] and x["block"]), "crash", sum(bool(x["on"]) and x["block"] and x["fault"]!="0x0" for x in r))
