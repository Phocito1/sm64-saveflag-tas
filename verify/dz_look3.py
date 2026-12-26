import json,glob,collections
D="runs/de/"; by=collections.defaultdict(set); fl=collections.Counter()
for g in glob.glob(D+"near578.*.jsonl"):
    for l in open(g):
        j=json.loads(l); by[j["a"]].add(tuple(j["raw"])); fl[j["a"],j["mute"]]+=1
print(fl)
for a,v in by.items():
    print(a,len(v),"raw lengths",collections.Counter(len(x) for x in v)); 
    for off in range(0,64,1):
        c=collections.Counter(bytes.fromhex("".join(r))[off] for r in v)
        if off in (0,4,8,12,16,20,24,28,32,36,40,44,52): print("  byte",off,"zero in",c[0],"top",c.most_common(4))
    for r in list(v)[:6]: print("   ",*r)
