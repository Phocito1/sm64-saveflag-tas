"""S-13: where does the time go in a sweep trial? (tooling)"""
import de_sweep as D
from de_lib import *
S = symbols = n64.symbols(); print([k for k in S if "ault" in k])
m, s, e = plain(D.FIRST); e += [0] * 3000
pool = [bytes.fromhex(x) for x in json.load(open(ROOT / "runs/bs/pool.json"))[:2000]]; rng = random.Random(3)
for i in range(14):
    a = rng.randrange(0x37E1A0, 0x380690, 8); m.load(s); m.movie(e); force(m, a, rng.choice(pool)); t = time.time(); r = []
    while m.vi < 5190:
        t1 = time.time(); m.frame(2); r.append(round(time.time() - t1, 2))
        if time.time() - t > 8: break
    print(hex(a), D.where(m), round(time.time() - t, 2), "vi", m.vi, r, [hex(m.u32(S[k])) for k in S if k == "__osFaultedThread"], flush=True)
