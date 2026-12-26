import json,sys
import rf_lib as F
w=F.World("ii8")
for src in ("runs/fast/po/farm.357_0.json","runs/fast/po/farm.374_0.json"):
    b=w.play(json.load(open(src))["tail"],long=60); print(src,{k:v for k,v in b.items() if k not in("fb","save")},flush=True)
