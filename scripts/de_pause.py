"""S-13, RESEARCH ONLY (forced debug byte, L2; no derail here): how long does "stop, pause, Exit Course" take from the long jump landing to the stage select? Starts from the state of stagesel_direct_1 at VI 4900, before the derail."""
from de_lib import *
from n64 import START, A
n64.DLL = ROOT / "external/n64headless/libn64.dll"
s, e = pickle.load(open(O / "direct1_4900.pkl", "rb")); m = N64(); PLAY = 0x8033B238; best = None
for land in (2282,):
    for k1 in range(0, 4):
        for k2 in range(1, 4):
            m.load(s); q = e[:land] + [0x00100000] * 4000; m.movie(q)
            while m.polls < land: m.frame()
            m.w32(0xA0000000 | 0x32D58C, 0x01000000); st = None
            while not m.u32(G + 12) & 1 << 27 and m.vi < 5100: m.frame()
            stop = (m.vi, m.polls, hex(m.u32(G + 12))); p = m.polls
            q = q[:p] + [START << 16] + [0] * k1 + [0x000000B0] + [0] * (k2 - 1) + [A << 16] + [0] * 4000; m.movie(q); mode, sel, seen = m.s16(PLAY), None, []
            while m.vi < 5400 and not sel:
                m.frame(); x = m.s16(PLAY)
                if x != mode: mode = x; seen.append((m.vi, x))
                if m.s16(FILE) == 4: sel = m.vi
            print("gaps", k1, k2, "action with pause flag at", stop, "play modes", seen, "select", sel, "=", sel and sel - stop[0], "VI after the stop", flush=True)
