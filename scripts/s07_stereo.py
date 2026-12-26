"""S-07 control: the same input behind the published movie's own menu (sound stays stereo). python scripts/s07_stereo.py <in.json> <out.json>"""
import json, sys
import m64lib
j = json.load(open(sys.argv[1]))
e = m64lib.load()[:161] + [int(v, 16) for v in j["input"]][214:]
j.update(name=j["name"] + "_stereo", far=j["far"] - 53, polls=len(e), input=[f"{v:08x}" for v in e], note="S-07 control: menu of the published movie (stereo), rest unchanged")
json.dump(j, open(sys.argv[2], "w"))
