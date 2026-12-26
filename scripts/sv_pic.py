"""S-18: play a file from power-on in cm (input only) and store the picture at some video frames.  python scripts/sv_pic.py <movie> <phase> <out prefix> <vi,vi,..>"""
import json, sys
import n64, rsp_vk
from cm_play import ROOT, setup
n64.DLL = ROOT / "external/n64headless_cm/libn64.dll"; m = n64.N64(recompiler=False); setup(m, "cm", int(sys.argv[2])); m.movie([int(v, 16) for v in json.load(open(sys.argv[1]))["input"]] + [0] * 6000)
for v in map(int, sys.argv[4].split(",")):
    while m.vi < v: m.frame()
    w, h, b = m.image(); rgb = bytearray(w * h * 3); rgb[0::3], rgb[1::3], rgb[2::3] = b[2::4], b[1::4], b[0::4]; f = f"{sys.argv[3]}.{v}.png"; rsp_vk.png(f, w, h, bytes(rgb)); print(f, w, h, "level", m.s16(n64.sym("gCurrLevelNum")), "dbg", m.u8(0x8032D58C), "audio", m.u8(0x8032D57C), flush=True)
