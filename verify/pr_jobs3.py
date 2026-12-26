import json
mk=lambda n,mv,ph,how:[n,["verify/pr_force.py",mv,ph,1000,f"runs/pr_review/F2.{n}.jsonl",how]]
C="runs/console_run_3.json"
json.dump([mk("a0",C,0,"derail"),mk("a733",C,733,"derail"),mk("a30",C,30,"keep"),mk("d30","runs/direct_run_30.json",0,"derail"),mk("d12","runs/direct_run_12.json",0,"derail")],open("runs/pr_review/jobs3.json","w"))
