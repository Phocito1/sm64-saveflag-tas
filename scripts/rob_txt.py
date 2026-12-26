import json,sys
o=open(sys.argv[2],"w")
for l in open(sys.argv[1]):
    if l.endswith("\n"):
        q=json.loads(l); o.write(q["id"]+" "+" ".join(q["tail"])+"\n")
