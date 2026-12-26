"""Turn a hit from search/moat_left.py into a standalone power-on movie file.
    python scripts/save_trigger.py <hit.jsonl> <line> <out.json>"""
import json
import pathlib
import sys

import m64lib

hit = json.loads(open(sys.argv[1]).read().splitlines()[int(sys.argv[2])])
e = m64lib.headset()[:hit["first"] + 59] + [int(v, 16) for v in hit["tail"]]
pathlib.Path(sys.argv[3]).write_text(json.dumps({
    "rom_sha1": "9bef1128717f958171a4afac3ed78ee2bb4e86ce", "start": "power-on, blank EEPROM",
    "unit": "one u32 per controller poll: buttons<<16 | x<<8 | y", "polls": len(e),
    "credit": "Polls 220 to %d are from the US 1 Key resync by rcombs (TASVideos user file 37135408704300908) of the "
              "published TASVideos movie 3264M; the menu route and the last %d polls are ours." % (hit["first"] + 58, len(hit["tail"])),
    "bad_pan": hit["bad_pan"], "input": [f"{v:08x}" for v in e]}))
print(len(e), "polls")
