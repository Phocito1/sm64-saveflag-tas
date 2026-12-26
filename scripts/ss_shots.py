"""S-11: pictures of a list from power-on (input only). python scripts/ss_shots.py <json> <prefix> <vi,vi,...>"""
import json, sys, n64
n64.DLL = n64.ROOT / "external/n64headless_vk/libn64.dll"
from rsp_vk import png
e = [int(v, 16) for v in json.load(open(sys.argv[1]))["input"]]; m = n64.N64(); m.movie(e + [0] * 4000)
for v in map(int, sys.argv[3].split(",")):
    while m.vi < v: m.frame()
    w, h, px = m.image(); r = bytearray(w * h * 3); r[0::3], r[1::3], r[2::3] = px[2::4], px[1::4], px[0::4]; png(f"{sys.argv[2]}_{v}.png", w, h, bytes(r))
