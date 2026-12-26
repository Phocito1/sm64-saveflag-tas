import json,glob,collections
for pat in ("runs/sh/fplaces.*.jsonl","runs/sh/places.jsonl","runs/xh/fplaces.*.jsonl"):
    s=[]
    for g in glob.glob(pat):
        for l in open(g):
            if l.endswith("\n"):
                j=json.loads(l)
                h=j.get("hits") or []
                for x in h:
                    if isinstance(x,list) and len(x)>3: s.append(x[2])
    s=[x for x in s if isinstance(x,int)]
    print(pat,len(s),"under 50:",sum(x<50 for x in s),sorted(s)[:12])
