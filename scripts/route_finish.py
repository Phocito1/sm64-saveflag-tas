import sys
sys.path.insert(0, r"C:\data\N64\scripts")
from route_lib import *
src, junkf, out, poll0 = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 5720
p = Play().undump(src)
mv = m64lib.headset()
print("movie joined at our poll", p.m.polls, "with baseline entry", poll0)
join = p.m.polls
for i in range(poll0, len(mv)):
    v = mv[i]; p.step(v >> 16, v >> 8 & 255, v & 255)
print(p.info())
for i in range(30):
    if p.act == 0x1909: break
    p.step()
print(p.info())
j = json.loads((RUN / junkf).read_text())
pathlib.Path(out).write_text(json.dumps({"rom_sha1": "9bef1128717f958171a4afac3ed78ee2bb4e86ce", "start": "power-on, blank EEPROM, no Expansion Pak",
  "level": "L2: not a real run. One forced RAM write (forced_write), everything else is controller input",
  "unit": "one u32 per controller poll: buttons<<16 | x<<8 | y", "polls": len(p.log),
  "forced_write": {"address": 0x207700, "bytes": j["junk"], "vi": j["vi"], "poll": j["poll"], "how": "8 words through 0xA0207700 after the video frame with this number"},
  "source": {"survivor": j["k"], "case": j["case"], "junk_seed": j["seed"], "baseline_input_reused_from_our_poll": join, "baseline_entry": poll0},
  "input": [f"{v:08x}" for v in p.log]}))
