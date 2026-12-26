import json,collections,glob,pathlib
R=pathlib.Path(r"C:\data\N64")
c=collections.Counter(); 
for g in glob.glob(str(R/"runs/de/mute11.*.jsonl")):
    for l in open(g):
        j=json.loads(l); c[j["kind"],j["r"]]+=1
        if j["kind"]=="578": d=bytes.fromhex(j["d"]); c["578 fit check",d[4]==0 and d[12]==0 and d[20]!=0]+=1; c["578 word0 zero",d[:4]==b"\0"*4]+=1; c["578 distinct"]=0
print(c)
ds=set(); 
for g in glob.glob(str(R/"runs/de/mute11.*.jsonl")):
    for l in open(g):
        j=json.loads(l)
        if j["kind"]=="578": ds.add(j["d"])
print("distinct 578 blocks",len(ds)); print(list(ds)[:6])
m=json.load(open(R/"runs/de/mute.32.json")); print("mute blocks",collections.Counter(hex(a) for a,d in m))
f=[d for a,d in m if a==0x32D578]; print("word0 zero",sum(d[:8]=="0"*8 for d in f),len(f)); print("distinct words0",collections.Counter(d[:8] for d in f).most_common(5))
H=collections.Counter(); ex={}
for g in sorted((R/"runs/ss").glob("hits.*.jsonl")):
    for l in open(g):
        if l.endswith("\n"):
            j=json.loads(l)
            if j.get("mode")=="ii8" and "tail" in j and "cpu" in j: H[j["pic"]]+=1; ex.setdefault(j["pic"],j)
print(H.most_common(15)); k=next(iter(ex)); print({a:(b if a!="tail" else len(b)) for a,b in ex[k].items()})
