"""S-17: the same run behind another menu head.  python scripts/cs_partner.py <run json> <head> <out json>"""
import json, sys
import rf_menu
j = json.load(open(sys.argv[1])); e = [int(v, 16) for v in j["input"]]; a = rf_menu.make(*map(int, j["head"].split(".") if "." in j["head"] else (j["head"][0], j["head"][1:])))[:2243]; b = rf_menu.make(*map(int, sys.argv[2].split(".")))[:2243]
assert e[:2188] == a[:2188]; f = b[:2188] + e[2188:]; assert a[2188:] == b[2188:]
json.dump(dict(j, head=sys.argv[2], partner_of=sys.argv[1], input=[f"{v:08x}" for v in f]), open(sys.argv[3], "w")); print(sys.argv[3], len(f), "differs at", [i for i in range(len(e)) if e[i] != f[i]][:3], "...", max(i for i in range(len(e)) if e[i] != f[i]))