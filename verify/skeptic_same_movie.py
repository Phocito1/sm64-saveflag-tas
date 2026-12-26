"""Read-only: is runs/trigger_natural.json the movie natural_pan.py tested, and where does its input come from?"""
import json
import pathlib
import struct

R = pathlib.Path(__file__).resolve().parents[1]
f = [int(v, 16) for v in json.loads((R / "runs/trigger_natural.json").read_text())["input"]]
menu = [int(v, 16) for v in json.loads((R / "runs/castle_headset.json").read_text())["input"]]
hit = json.loads((R / "runs/moat_left_105.jsonl").read_text().splitlines()[0])
for name in ("userfile.bin", "Super Mario 64 (U) 1key.m64"):
    raw = (R / "external/movies/us-1key-2016" / name).read_bytes()
    print(name, raw[:4], len(raw))
raw = (R / "external/movies/us-1key-2016/userfile.bin").read_bytes()
samples = struct.unpack_from("<I", raw, 0x18)[0]
pub = list(struct.unpack_from(">%dI" % min(samples, (len(raw) - 0x400) // 4), raw, 0x400))
tested = (menu[:220] + pub[161:])[:hit["first"] + 59] + [int(v, 16) for v in hit["tail"]]
print("same as tested movie:", tested == f, len(f), len(tested))
stereo = pub[:hit["first"]] + [int(v, 16) for v in hit["tail"]]
print("their stereo control: entries", len(stereo), "from poll", 161, "on identical to headset from 220:", stereo[161:] == f[220:])
prev = None
print("menu route, changes only, first 220 polls:")
for i, v in enumerate(f[:220]):
    if v != prev and i > 60:
        print(i, f"{v:08x}", end="  ")
    prev = v
print()
bad = [i for i, v in enumerate(f) if any(abs((b ^ 0x80) - 0x80) > 80 for b in (v >> 8 & 255, v & 255))]
print("polls with a stick axis beyond 80:", len(bad), "of", len(f), "in our tail:", len([i for i in bad if i >= 2464]))
print("polls with opposite D-pad:", sum((v >> 24 & 3) == 3 or (v >> 24 & 12) == 12 for v in f), "reserved bits:", sum(bool(v & 0x00C00000) for v in f))
