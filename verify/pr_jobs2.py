import json
j=[[f"f733",["verify/pr_force.py","runs/console_run_3.json",733,1500,"runs/pr_review/force733.jsonl","derail"]],["f30",["verify/pr_force.py","runs/console_run_3.json",30,1500,"runs/pr_review/force30.jsonl","keep"]],["fd30",["verify/pr_force.py","runs/direct_run_30.json",0,1500,"runs/pr_review/forced30.jsonl","derail"]],["fd12",["verify/pr_force.py","runs/direct_run_12.json",0,1500,"runs/pr_review/forced12.jsonl","derail"]]]
json.dump(j,open("runs/pr_review/jobs2.json","w"))
