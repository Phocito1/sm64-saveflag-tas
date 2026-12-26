"""S-03: per video frame view of the audio tasks around the derail, our build.  python scripts/rob_trace.py <setup> <tails.txt> [from the setup's own state at poll 2248]"""
import hashlib
import pickle
import sys
from rob_lib import console, sym, HEAD, R
import m64lib
setup = sys.argv[1]
m, T, A, head = console(setup, log=False), sym("gGlobalTimer"), sym("gAudioTasks"), m64lib.headset()[:HEAD]
base = pickle.load(open(f"runs/rob/head_{setup.replace(':', '_').replace('=', '')}.state", "rb"))
m.frame()
pic = lambda: hashlib.md5(m.rdram(0x3B5000 + 640 * 158, 640 * 38)).hexdigest()[:8]
for l in open(sys.argv[2]):
    c = l.split()
    e = head + [int(v, 16) for v in c[1:]]
    m.load(base)
    m.d.n64_rob_reset()
    m.movie(e + [R] * 400)
    print("TRACE", c[0])
    while m.polls < len(e) - 14:
        m.frame()
    m.dma_log(True)
    for i in range(24):
        p = pic()
        m.frame()
        odd = [hex(x[1]) for x in m.dma_log(True) if x[4] and not x[0]][:2]
        print(m.vi, "poll", m.polls, "timer", m.u32(T), "pic before", p, "after", pic(), "ends", *(hex((m.u32(A + 0x50 * i + 0x30) & 0xffffff) + m.u32(A + 0x50 * i + 0x34))[2:] for i in (0, 1)),
              "states", m.u32(A + 0x48), m.u32(A + 0x98), "afc", m.u32(A - 0x20), "ODD" if odd else "", odd)
