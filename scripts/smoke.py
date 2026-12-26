"""Boot test: speed, determinism and state round trip for the headless core."""
import hashlib
import sys
import time

from n64 import N64, START, sym

m = N64(recompiler="--interp" not in sys.argv)
t = time.time()
for i in range(20):
    m.frame(30)
    if i % 4 == 3:
        print(f"vi {m.vi} globalTimer {m.u32(sym('gGlobalTimer'))} level {m.s16(sym('gCurrLevelNum'))} "
              f"polls {m.polls} pc {m.reg(32) & 0xffffffff:08x} rspTasks {m.rsp_tasks}")
print(f"{m.vi / (time.time() - t):.0f} VI/s")
s = m.save()


def run():
    m.pad(START); m.frame(4); m.pad(); m.frame(116)
    return hashlib.sha1(m.read(0x80000000, 0x400000)).hexdigest()[:12]


a = run(); m.load(s); b = run(); m.load(s); c = run()
print("state replay", a, b, c, "ok" if b == c else "DIFFERS", "(first run)", "same" if a == b else "differs")
print("level", m.s16(sym("gCurrLevelNum")), "state bytes", len(s[1]))
