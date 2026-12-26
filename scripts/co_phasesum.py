import json,collections
R=[json.loads(l) for l in open("runs/co/phase.jsonl")]
for n in sorted({r["run"] for r in R}):
    q=[r for r in R if r["run"]==n]; print(n,len(q),"glitch",sum(r["glitch"] is not None for r in q),"key/byte",sum(r["land"] for r in q),"alive",sum(r["alive"] for r in q),"both",sum(r["land"] and r["alive"] for r in q))
    for (e,f,a),c in collections.Counter((r["glitch"]["e"] if r["glitch"] else None,r["flags"],r["alive"]) for r in q).most_common(): print("   ",e,f,"alive" if a else "stops",c)
