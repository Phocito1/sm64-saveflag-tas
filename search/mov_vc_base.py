"""Replay the US 1 Key movie with our headset menu in front, up to a poll of the original movie; cache a search state.

    python search/mov_vc_base.py <movie poll> [log_from]
State goes to runs/mov_cache/vc_<poll>.pkl (search convenience only). Prints Mario from log_from on.
"""
import pickle
import sys
import time
from mov_common import *
import m64lib

SHIFT = 59


def load(poll):
    """Tas at a movie poll in the headset version."""
    f = CACHE / f"vc_{poll}.pkl"
    t = Tas()
    e = m64lib.headset()
    if f.exists():
        state, n = pickle.loads(f.read_bytes())
        t.m.load(state)
        t.log = e[:n]
    else:
        for v in e[:poll + SHIFT]:
            t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
        f.write_bytes(pickle.dumps((t.m.save(), len(t.log))))
    return t, e


if __name__ == "__main__":
    t0 = time.time()
    poll = int(sys.argv[1])
    t, e = load(poll)
    print("loaded", St(t), "sound mode", t.sound_mode, "polls", t.m.polls, "log", len(t.log), round(time.time() - t0, 1), "s")
    for i in range(poll, int(sys.argv[2]) if len(sys.argv) > 2 else poll):
        v = e[i + SHIFT]
        t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
        print(i + 1, f"{v:08x}", St(t))
