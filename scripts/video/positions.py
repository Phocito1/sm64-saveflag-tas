"""Position in the recorded video file of given video frames (VI): the recorder gives every picture the length of its sound.   python scripts/video/positions.py <movie.json> <out.json> <last vi>"""
import ctypes as C, json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import n64
n64.DLL = ROOT / "external/n64headless_av/libn64.dll"
m = n64.N64(); m.d.n64_sound.restype = C.c_uint32
m.movie([int(v, 16) for v in json.load(open(sys.argv[1]))["input"]])
snd, t, pos = (C.c_int16 * 400000)(), 0, [0.0]
while m.vi < int(sys.argv[3]):
    m.frame(); pos.append(t / 48000); t += m.d.n64_sound(snd, len(snd))
json.dump(pos, open(sys.argv[2], "w")); print(len(pos), [round(pos[i], 3) for i in (1, 100, 804, 5011, 11018) if i < len(pos)])
