import json
P=[0,8,15,23,30,1435,1443,1450,1458,733,366,1099]
j=[["tr_deep0",["verify/pr_trace.py","runs/console_run_3.json",0,1,5030,"runs/pr_review/tr_deep0.json"]]]
j+=[[f"ph{p}",["verify/pr_trace.py","runs/console_run_3.json",p,0,5300,f"runs/pr_review/ph{p}.json"]] for p in P]
json.dump(j,open("runs/pr_review/jobs1.json","w"))
