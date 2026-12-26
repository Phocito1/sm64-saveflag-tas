"""S-12: put a stored route behind a power-on hit with the new head (copy of ac_join.py). Only input lists are joined.
    python scripts/rf_join.py <hit list json (runs/rf/po/*.list.json)> <landing poll> <route json> <its landing poll> <out json> [stereo-list too]"""
import json, sys
hit, p1, src, p2, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), sys.argv[5]
e = ([int(v, 16) for v in json.load(open(hit))["input"]] + [0x00100000] * 4000)[:p1]
r = json.load(open(src)); e += [int(v, 16) for v in r["input"]][p2:]
json.dump(dict(rom_sha1=r["rom_sha1"], start=r["start"], unit=r["unit"], setting="ares v148 headless, see S-12", polls=len(e), hit=hit, landing_poll=p1, route=src, route_landing_poll=p2, note=" ".join(sys.argv[6:]), ram_writes=0, input=[f"{v:08x}" for v in e]), open(out, "w"))
print(out, len(e), "last input poll", max(i for i, v in enumerate(e) if v) + 1)
