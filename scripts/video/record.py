"""Record an input file from power-on as a 1440x1080 MP4 with sound. Only controller input goes in: every write call is blocked.
The 3D picture is drawn at 4 times the size for the video (N64_UPSCALE). The game keeps reading its own normal picture, so the run does not change.

    python scripts/video/record.py <movie.json> <out.mp4> [first vi] [last vi] [cm | cm:<phase>] [credit:<text shown after the last input>]
cm = console sound model of research/S-16 (scripts/video/build_cm.sh), a changed research build. The movie clock is the same.
Give [last vi]: "The End" is not seen through gCurrLevelNum after normal credits. It comes about 18,100 video frames after the Grand Star. The clock in the strip counts video frames from power-on at the emulator's rate and stops at the
last input. Milestones go to <out>.txt, so the recording can be compared with verify/replay_inputonly.py.
"""
import ctypes as C
import json
import os
import pathlib
import struct
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import n64  # noqa: E402

AV = ROOT / "external/n64headless_av"
os.environ.setdefault("N64_UPSCALE", "4")
credit = next((a for a in sys.argv[1:] if a.startswith("credit:")), None)
if credit:
    sys.argv.remove(credit)
cm = next((a for a in sys.argv[1:] if a == "cm" or a.startswith("cm:")), None)
if cm:
    sys.argv.remove(cm)
n64.DLL = ROOT / "external/n64headless_avcm/libn64.dll" if cm else AV / "libn64.dll"
src, out = sys.argv[1], sys.argv[2]
first = int(sys.argv[3]) if len(sys.argv) > 3 else 0
stop = int(sys.argv[4]) if len(sys.argv) > 4 else 60000
e = [int(v, 16) for v in json.load(open(src))["input"]]
last_input = max(i for i, v in enumerate(e) if v) + 1
m = n64.N64(recompiler=not cm)
if cm:
    for k, v in ((3, 32), (4, int(cm[3:] or 0)), (5, 5)):
        m.d.n64_rob_knob(C.c_int(k), C.c_longlong(v))


def blocked(*a, **k):
    raise RuntimeError("something other than controller input was attempted")


for name in ("w32", "w16", "w8", "wf32", "set_reg", "set_freg", "load", "save", "on_cpu", "on_rsp"):
    setattr(m, name, blocked)
m.d.n64_sound.restype = C.c_uint32
m.movie(e)
S = n64.sym
LV, AR, T, G, CR = S("gCurrLevelNum"), S("gCurrAreaIndex"), S("gGlobalTimer"), S("gMarioStates"), S("gCurrCreditsEntry")
RATE = 59.826  # video frames per second, checked against the sound clock at the end
snd, px = (C.c_int16 * 400000)(), (C.c_uint32 * (2560 * 2304))()
log = open(out + ".txt", "w")
enc = subprocess.Popen([str(ROOT / "external/n64headless_hd/enc.exe"), out], stdin=subprocess.PIPE, stdout=log)
where = flags = None
timer, since, total, done, star, end = -1, 0, 0, None, False, None
while m.vi < stop:
    m.frame()
    n = m.d.n64_sound(snd, len(snd))
    total += n
    t = m.u32(T)
    if t != timer:
        timer, since = t, m.vi
    k, f = (m.s16(LV), m.s16(AR)), m.u32(0x80207708)
    if k != where or f != flags:
        where, flags = k, f
        print(f"vi {m.vi} poll {m.polls} level {k[0]}.{k[1]} flags {f:08x}", file=log, flush=True)
    if done is None and m.polls >= last_input:
        done = m.vi
        print(f"vi {m.vi} last input", file=log, flush=True)
    if not star and m.u32(G + 12) == 0x1909:
        star = True
        print(f"vi {m.vi} grand star", file=log, flush=True)
    if end is None and star and k[0] == 25:
        end = m.vi
    if m.vi >= first:
        s = (done or m.vi) / RATE
        note = (credit[7:] if credit else "Start and Bowser parts: input of the US 1 Key TAS (rcombs)") if done else "Game stands still after the glitch" if m.vi - since > 60 and m.vi > 1000 else ("TAS, controller input only. ares with console sound timing" if cm else "TAS (tool-assisted), controller input only, ares emulator")
        text = f"{note}\tframe {done or m.vi}   {int(s // 60)}:{s % 60:05.2f}".encode("utf-16le")
        wh = m.d.n64_image(px, len(px))
        w, h = wh >> 16, wh & 0xFFFF
        enc.stdin.write(struct.pack("<5I", w, h, n, len(text), e[m.polls - 1] if 0 < m.polls <= len(e) else 0))
        enc.stdin.write(memoryview(px).cast("B")[:w * h * 4])
        enc.stdin.write(memoryview(snd).cast("B")[:n * 4])
        enc.stdin.write(text)
    if end and m.vi > end + 600:
        break
enc.stdin.close()
rc = enc.wait()
print(f"end vi {m.vi} measured rate {m.vi * 48000 / total:.4f} encoder exit {rc}", file=log)
