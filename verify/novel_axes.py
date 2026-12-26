"""Search test from save states of an input-only run (no RAM writes). Are sound and picture really independent axes?
For fixed movement plans only the poll from which R is held (r0, camera) changes; aiming is redone each time. Reports picture hash, list end, and the first
derailed writes. If the list end and writes change with the camera, the offline product (pictures) x (sound states) of N-01 is not a set of reachable pairs.
    python verify/novel_axes.py <log> <seed> <plans> <r0 values>      Movement code follows scripts/tol_farm.py (Farm.play)."""
import collections, hashlib, json, pathlib, random, sys
root = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "scripts"), str(root / "search")]
import rsp_vk  # noqa
import m64lib
import mov_vc_farm as F
from mov_vc_try import aim
from n64 import A, B, Z
from tas import Tas
R, FB1 = 0x00100000, 0x3B5000
out = open(sys.argv[1], "a"); rng = random.Random(int(sys.argv[2]))
class Farm(F.Farm):
    def __init__(self):
        self.t, self.e, self.pans = Tas(), m64lib.headset(), []
        for v in self.e[:F.BASE + F.SHIFT]: self.t.step(v >> 16, v >> 8 & 0xFF, v & 0xFF)
        self.s = self.t.save()
    def play(self, pl, r0, kick):
        t = self.t; t.load(self.s); js, start, p = F.jumps(pl["p"]), len(t.log), pl["p"]
        go = lambda b, x=0, y=0: self.step(b, x, y, False)
        for q in range(F.BASE + 1, p + 1):
            r = F.R if q >= r0 else 0
            if q in js:
                sg = pl["signs"].get(q, 0)
                go(Z | A | r, *(aim(t, F.s16f(F.YAW0 + (0 if sg > 0 else 0x8000))) if sg else (0, 0)))
            else: go(Z | r, 0, -80 if q in pl["early"] else 0)
        for i in range(5): go(Z | F.R | A, 0, -80 if i < pl["late"] else 0)
        go(F.R | A, *aim(t, pl["yaw1"])); go(F.R | A | B)
        for i in range(3): go(F.R, 0, -80 if i < pl["late"] - 5 else 0)
        for n, yaw in ((pl["n1"] + 1, pl["yaw1"]), (pl["n2"] + 3, pl["yaw2"])):
            far = self.q.pos
            for _ in range(n):
                q = go(F.R, *aim(t, yaw))
                if max(abs(q.pos[0] - far[0]), abs(q.pos[2] - far[2])) > 30000: break
            else: return None
        return t.log[start:] + [R | (B << 16 if i == kick else 0) for i in range(8)]
f = Farm(); m = f.t.m; head = f.e[:F.BASE + F.SHIFT]
def run(e):
    m.load(f.s[0]); m.movie(e + [R] * 400); m.dma_log(True); first = None; wr = []; pic = b""; n = 0; bad = set()
    while m.polls < len(e) + 8 and (first is None or n < 4):
        pre = m.rdram(FB1 + 640 * 158, 640 * 38) if first is None and m.polls > len(e) - 14 else b""
        m.frame(); n += first is not None
        for w, dr, sp, ln, cnt, sk, pc, task in m.dma_log(True):
            if cnt:
                bad.add(task)
                if first is None: first, pic = (dr if cnt == 255 and sp == 0x380 else 0, m.vi), pre
            if w and task in bad and cnt == 0 and not 0x1C1000 <= dr < 0x201000: wr.append(hex(dr))
    return first, hashlib.md5(pic).hexdigest()[:8], wr[:4]
done = 0
while done < int(sys.argv[3]):
    c = list(F.plans(rng, rng.choice((2228, 2230, 2232, 2234, 2236))))
    if not c: continue
    pl = rng.choice(c)
    rows, kick = [], rng.choice((0, 0, 1, 2)) if pl["xs"][1] <= -79900 else 1
    for r0 in rng.sample(range(2193, 2226), int(sys.argv[4])):
        try: tail = f.play(pl, r0, kick)
        except RuntimeError: continue
        if tail is None: continue
        pos = [round(q) for q in f.q.pos]; a = run(head + tail); rows.append((r0, a)); print(json.dumps(dict(plan=done, r0=r0, end=a[0] and hex(a[0][0]), vi=a[0] and a[0][1], pic=a[1], wr=a[2], pos=pos)), file=out, flush=True)
        if len(rows) == 1:
            b = run(head + tail); print(json.dumps(dict(plan=done, repeat_same=b == a)), file=out, flush=True)
    d = [r[1] for r in rows if r[1][0]]
    if len(d) < 2: continue
    done += 1
    print(json.dumps(dict(plan=done - 1, SUMMARY=True, tried=len(rows), derails=len(d), pictures=len({x[1] for x in d}), ends=dict(collections.Counter(hex(x[0][0]) for x in d)),
                          distinct_writes=len({json.dumps(x[2]) for x in d}))), file=out, flush=True)


