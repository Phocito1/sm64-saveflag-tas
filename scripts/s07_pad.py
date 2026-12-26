"""S-07: complete list = input list + R held for 60 polls (what s07_play.py plays anyway). python scripts/s07_pad.py <in.json> <out.json>"""
import json, sys
j = json.load(open(sys.argv[1]))
j["input"] += ["00100000"] * 60
j.update(polls=len(j["input"]), name=j["name"] + "_pad")
json.dump(j, open(sys.argv[2], "w"))
