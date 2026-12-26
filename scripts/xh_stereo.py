"""S-08 control: a full run behind the published movie's own menu (sound stays stereo), rest unchanged. python scripts/xh_stereo.py <in> <out>"""
import json, sys
sys.path.insert(0, "scripts")
import m64lib
j = json.load(open(sys.argv[1]))
e = m64lib.load()[:161] + [int(v, 16) for v in j["input"]][214:]
json.dump(dict(name="stereo control of " + sys.argv[1], polls=len(e), input=[f"{v:08x}" for v in e]), open(sys.argv[2], "w"))
print(len(e))
