import json,glob
o=open("runs/xh/seeds.jsonl","w"); seen=set()
for g in glob.glob("runs/xh/bad_walk/fplaces.*.jsonl"):
    for l in open(g):
        j=json.loads(l)
        if any(int(h[1],16)&0x200 and h[2]<=64 for h in j["hits"]) and j["pic"] not in seen: seen.add(j["pic"]); o.write(l); print(l[:300])
print("now:")
for g in glob.glob("runs/xh/fplaces.*.jsonl"):
    for l in open(g):
        j=json.loads(l)
        for h in j["hits"]:
            if int(h[1],16)&0x200 and h[2]<=66: print(j["pic"],j["head"],j["r0"],h)
