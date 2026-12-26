import json
a = json.load(open("runs/s07/exit_best.json")); b = json.load(open("runs/final/saveflag_run_v3_checked.json"))["input"]
a["input"] = a["input"][:2304] + ["00100000"] * 21 + b[2391:2491]
a.update(name="s07 exit then the v3 input after its arrival", polls=len(a["input"]))
json.dump(a, open("runs/s07/exit_then_v3.json", "w"))
