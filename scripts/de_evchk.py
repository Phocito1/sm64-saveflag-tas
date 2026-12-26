"""S-13, RESEARCH ONLY (L2): put the blocks that the offline models call good (eval.*.json, scr.*.json) into the emulator before the exit of VCUtM. Does "The End" really start?
    python scripts/de_evchk.py <n per file> <files...>"""
import de_sweep as D, threading, os
from de_lib import *
m, s, e = plain(D.FIRST); e += [0] * 3000; beat = [time.time()]
def dog():
    while True:
        time.sleep(1)
        if time.time() - beat[0] > 8: print("emulator stuck, stop", flush=True); os._exit(3)
threading.Thread(target=dog, daemon=True).start()
for f in sys.argv[2:]:
    L = json.load(open(O / f)); random.Random(5).shuffle(L); c = collections.Counter(); per = collections.defaultdict(collections.Counter)
    for a, d in L[:int(sys.argv[1])]:
        beat[0] = time.time(); m.load(s); m.movie(e); force(m, a, bytes.fromhex(d)); r = D.run(m)
        if "ending" in r:                                              # does it go on to the picture? the cake script sleeps 60 frames, then loops at +0x74
            for _ in range(8): m.frame(50); beat[0] = time.time()
            r = "ENDING, cake script " + ("runs" if ending(m) and m.u32(CMD) & 0xFF >= 0x24 and not m.u32(D.FAULT) else "stopped")
        c[r] += 1; per[hex(a)][r] += 1
    print(f, len(L), dict(c)); [print("   ", k, dict(v)) for k, v in sorted(per.items())]
    sys.stdout.flush()
