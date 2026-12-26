import json,glob
for g in glob.glob("runs/pc/force.*.jsonl"):
    for l in open(g):
        j=json.loads(l); w=j["w"]
        if isinstance(w,list) and w[0] in (0x32D578,0x32D570) and j["rst"]==0 and j["dbg"]: print(hex(w[0]),hex(w[1]),hex(w[2]),"aud",j["aud"],"dbg",j["dbg"],"sel",j["select"],"alive",j["alive"],"done",j["done"])
print()
for g in ("runs/pr_review/force.jsonl","runs/pr_review/force733.jsonl","runs/pr_review/force30.jsonl"):
    try: F=open(g)
    except OSError: continue
    for l in F:
        j=json.loads(l); print(j["phase"],j["kind"],j["w"] and j["w"]!="back" and hex(j["w"][1]),j["d"],"sel",j["select"],"alive",j["alive"],"done",j["done"],"dbg",j["debug"],"aud",j["audio"],j["levels"])
