"""Offline check of S-07 section 2 with the game's own tables: how far does clamp_pitch turn the view away from a Mario who is ~62 million units off?
Own code: tables from include/trig_tables.inc.c, atan2s from math_util.c:698-749, vec3f_set_dist_and_angle from math_util.c:647."""
import glob
import json
import math
import pathlib
import re
import struct
ROOT = pathlib.Path(__file__).resolve().parents[1]
t = (ROOT / "external/sm64/include/trig_tables.inc.c").read_text()
a, b = t.split("gArctanTable", 1)
SIN = [float(x) for x in re.findall(r"-?\d+\.\d+(?:e-?\d+)?(?=f?\s*,)", a)]
ATN = [int(x, 0) for x in re.findall(r"0x[0-9A-Fa-f]+|\b\d+\b", b.split("{", 1)[1])]
print("tables", len(SIN), len(ATN))


def f32(x):
    return struct.unpack("f", struct.pack("f", x))[0]


def sins(x):
    return SIN[(x & 0xFFFF) >> 4]


def coss(x):
    return SIN[((x & 0xFFFF) >> 4) + 0x400]


def look(y, x):
    return ATN[0] if x == 0 else ATN[int(f32(f32(f32(y / x) * 1024) + .5))]


def atan2s(y, x):
    if x >= 0:
        if y >= 0:
            r = look(x, y) if y >= x else 0x4000 - look(y, x)
        else:
            y = -y
            r = 0x4000 + look(y, x) if y < x else 0x8000 - look(x, y)
    else:
        x = -x
        if y < 0:
            y = -y
            r = 0x8000 + look(x, y) if y >= x else 0xC000 - look(y, x)
        else:
            r = 0xC000 + look(y, x) if y < x else -look(x, y)
    return r & 0xFFFF


def camx(mario, lak):
    d = [mario[i] - lak[i] for i in range(3)]
    yaw = atan2s(d[2], d[0])
    s, c = sins(yaw), coss(yaw)                      # view direction (s, c) in x, z; camera right = (-c, s)
    return yaw, d[0] * -c + d[2] * s


for f in [str(ROOT / "runs/s07/exit_12.json")] + sorted(glob.glob(str(ROOT / "runs/s07/rate/*.json"))) + sorted(glob.glob(str(ROOT / "runs/sh_review/rate/*.json"))):
    j = json.load(open(f))
    p = j["plan"]
    far = re.search(r"^2302 .*?p \[(-?\d+), (-?\d+), (-?\d+)\]", open(f[:-5] + ".txt").read(), re.M) if pathlib.Path(f[:-5] + ".txt").exists() else None
    m = [int(v) for v in far.groups()] if far else [2098547, -774, -62134288] if "exit_12" in f else None
    if m:
        yaw, x = camx(m, j["lak"])
        print(pathlib.Path(f).stem, "camera", j["lak"], "view yaw", yaw - 65536 if yaw > 32767 else yaw, "true yaw %.2f" % (math.atan2(m[0] - j["lak"][0], m[2] - j["lak"][2]) * 32768 / math.pi), "camera x calculated", round(x), "logged", j["cam"][0])
