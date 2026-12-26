import json, sys
# full input list from a power-on job of xh_check.py:  python scripts/xh_full.py <po json> <out json> <name>
sys.path.insert(0, "scripts")
from xh_check import entries
j = json.load(open(sys.argv[1])); e = entries(j)
json.dump(dict(name=sys.argv[3], pic=j["pic"], flags=j["flags"], stars=j["stars"], note="S-08 key hit, input from power-on up to the derail", source=sys.argv[1], input=[f"{v:08x}" for v in e]), open(sys.argv[2], "w"))
print(len(e))
