"""S-12: stereo control of the same length (method of verify/xr_prep2.py): the stick movement to the left comes before the A press at poll 163, so the press lands on Stereo.  python scripts/rf_stereo.py <run json> <out json>"""
import json, sys
e = [int(v, 16) for v in json.load(open(sys.argv[1]))["input"]]; c = list(e)
left = [i for i in range(164, 175) if e[i] >> 8 & 0xFF]
for i in range(164, 175): c[i] = e[i] & 0xFFFF00FF
for q, i in enumerate(left): c[150 + q] = 0x8000
json.dump(dict(input=[f"{v:08x}" for v in c], note="stereo control of " + sys.argv[1]), open(sys.argv[2], "w"))
print("left polls", len(left), "changed", [i for i in range(len(e)) if e[i] != c[i]])
