"""Play an input file from power-on in the changed ares and print what happens. Optional: record it as a video.

    python emulator/play.py <your US ROM.z64> <file.m64> [--video out.mp4] [--stop 6200] [--phase 0] [--plain]

--stop    last video frame to play. Without it the player stops a while after the last input.
--phase   where the console's sound clock stands at the start, 0 to 1465 (see README.md). 0 is the setting of the videos.
--plain   normal ares sound timing instead of the console measurements. The glitch misses there, for comparison.
--note    text in the video after the last input.

Only controller input goes in. The game's memory is read, never written. Needs Python 3.9 or newer and nothing else.
"""
import argparse
import ctypes as C
import hashlib
import pathlib
import struct
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "build"
SHA1 = "9bef1128717f958171a4afac3ed78ee2bb4e86ce"
RATE = 59.826  # video frames per second
# addresses in the US version
LEVEL, CREDITS = 0x8032DDF8, 0x8032DDD0
MARIO_ACTION, SAVE_FLAGS, DEBUG_SELECT = 0x8033B17C, 0x80207708, 0x8032D58C
GRAND_STAR = 0x00001909
NAMES = {1: "file select or title", 6: "castle", 16: "castle grounds", 18: "Vanish Cap Under the Moat", 21: "Bowser in the Sky",
         25: "The End", 26: "(stage select menu, on the way to stage 25)", 34: "last Bowser fight"}

p = argparse.ArgumentParser()
p.add_argument("rom"), p.add_argument("m64"), p.add_argument("--video"), p.add_argument("--note", default="")
p.add_argument("--stop", type=int), p.add_argument("--phase", type=int, default=0), p.add_argument("--plain", action="store_true")
a = p.parse_args()

if hashlib.sha1(pathlib.Path(a.rom).read_bytes()).hexdigest() != SHA1:
    sys.exit("This is not the US version as a big-endian .z64 file (SHA-1 " + SHA1 + ").")
raw = pathlib.Path(a.m64).read_bytes()
if raw[:4] != b"M64\x1a" or struct.unpack_from("<H", raw, 0x1C)[0] != 2:
    sys.exit("This is not an .m64 file that starts at power-on.")
count = struct.unpack_from("<I", raw, 0x18)[0]
pads = struct.unpack_from(f">{count}I", raw, 0x400)
last = max(i for i, v in enumerate(pads) if v) + 1

if a.video:
    import os
    os.environ.setdefault("N64_UPSCALE", "4")  # draws a sharper picture for the video. The game still reads its own normal picture
d = C.CDLL(str(OUT / "n64.dll"))
d.n64_polls.restype = C.c_uint64
for f in ("n64_r32", "n64_r16", "n64_r8", "n64_image", "n64_sound"):
    getattr(d, f).restype = C.c_uint32
if d.n64_init(str(a.rom).encode(), str(OUT / "ares/mia/Firmware/Nintendo 64").encode(), b"", 0, 0):
    sys.exit("The emulator did not start.")
if not a.plain:
    for knob, value in ((3, 32), (4, a.phase), (5, 5)):
        d.n64_rob_knob(C.c_int(knob), C.c_longlong(value))
d.n64_movie((C.c_uint32 * count)(*pads), count)


def u32(x): return d.n64_r32(C.c_uint32(x))
def u16(x): return d.n64_r16(C.c_uint32(x))
def u8(x): return d.n64_r8(C.c_uint32(x))


enc = subprocess.Popen([str(OUT / "enc.exe"), a.video], stdin=subprocess.PIPE) if a.video else None
px, snd = (C.c_uint32 * (2560 * 2304))(), (C.c_int16 * 400000)()
vi, old, done, star, credits = 0, None, None, False, False


def say(text):
    s = vi / RATE
    print(f"frame {vi:6}  {int(s // 60)}:{s % 60:05.2f}  {text}", flush=True)


while True:
    d.n64_frame()
    vi += 1
    polls, level, flags, debug = d.n64_polls(), u16(LEVEL), u32(SAVE_FLAGS), u8(DEBUG_SELECT)
    now = (level, flags, debug)
    if vi > 200 and now != old:
        if old is None or level != old[0]:
            say(f"level {level} {NAMES.get(level, '')}")
        if old and flags != old[1]:
            say(f"save flags are now {flags:08X}")
        if old and debug != old[2]:
            say(f"stage select byte is now {debug:02X}")
        old = now
    if done is None and polls >= last:
        done = vi
        say("last input")
    if not star and u32(MARIO_ACTION) == GRAND_STAR:
        star = True
        say("Grand Star")
    if not credits and u32(CREDITS) and vi > 1000:
        credits = True
        say("credits")
    if enc:
        n = d.n64_sound(snd, len(snd))
        s = (done or vi) / RATE
        left = a.note if done and a.note else "TAS, controller input only. " + ("ares v148" if a.plain else "ares with console sound timing")
        text = f"{left}\tframe {done or vi}   {int(s // 60)}:{s % 60:05.2f}".encode("utf-16le")
        wh = d.n64_image(px, len(px))
        w, h = wh >> 16, wh & 0xFFFF
        enc.stdin.write(struct.pack("<5I", w, h, n, len(text), pads[polls - 1] if 0 < polls <= count else 0))
        enc.stdin.write(memoryview(px).cast("B")[:w * h * 4])
        enc.stdin.write(memoryview(snd).cast("B")[:n * 4])
        enc.stdin.write(text)
    if a.stop and vi >= a.stop or not a.stop and done and vi > done + 1800:
        break
if enc:
    enc.stdin.close()
    enc.wait()
say("stopped")
