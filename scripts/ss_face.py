"""S-11: exact far moves. The picture depends on the camera place P AND on Mario's last facing (16 values, 0x1780 to 0x178F: he turns by 0x800 from the direction of the first far move).
sh_fast.py drew with the facing of its template only, so about half of its pictures were not the picture of the real play. Here the stick for the first far move is chosen for an exact facing.
    python scripts/ss_face.py <plan number>       -> runs/ss/face.<n>.json: one real input for each facing (states of an input-only run, no RAM write)"""
import json, random, struct, sys, collections, time
import sh_lib as H
from sh_lib import L, D
from n64 import sym
from sh_render import LK, Quick, f4
import numpy as np, math
O, GM, GCAM = L.P.ROOT / "runs/ss", sym("gMarioStates"), sym("gCamera")
def plans():
    """one plan per (second yaw, speed), spread over the speeds"""
    k = {}
    for l in open(D / "pics.31.jsonl"):
        q = json.loads(l)
        if q["pic"] != "3596a469": k.setdefault((q["plan"]["yaw2"], q["plan"]["v"]), q["plan"])
    v = [k[a] for a in sorted(k)]; random.Random(9).shuffle(v)
    for p in v: p["signs"] = {int(a): b for a, b in p["signs"].items()}
    return v
def table(m):
    """{exact angle of the stick, as the game computes it: raw stick}"""
    T = np.frombuffer(m.read(0x8038B000, 0x802), ">u2").astype(int); t = lambda a, b: int(T[int(f4(f4(f4(f4(a) / f4(b)) * f4(1024)) + f4(.5)))]) if b else int(T[0]); out = {}
    def atan(y, x):
        if x >= 0:
            if y >= 0: r = t(x, y) if y >= x else 0x4000 - t(y, x)
            else: y = -y; r = 0x4000 + t(y, x) if y < x else 0x8000 - t(x, y)
        else:
            x = -x
            if y < 0: y = -y; r = 0x8000 + t(x, y) if y >= x else 0xC000 - t(y, x)
            else: r = 0xC000 + t(y, x) if y < x else -t(x, y)
        return r & 0xFFFF
    for x in range(-88, 89):
        for y in range(-88, 89):
            sx = 0 if abs(x) < 8 else x - 6 if x > 0 else x + 6; sy = 0 if abs(y) < 8 else y - 6 if y > 0 else y + 6; g = math.hypot(sx, sy)
            if g >= 66: out.setdefault(atan(-sy, sx), (x, y))
    return out
class Face:
    """H.World with exact facings"""
    def __init__(self, w): self.w, self.tab = w, table(w.plain)
    def yaw(self): m = self.w.plain; return m.u16(m.u32(GCAM) + 2)
    def reach(self, yaw): return [f for f in range(0x1780, 0x1790) if (f - 0x800 - yaw) & 0xFFFF in self.tab]
    def branch(self, pl, f):
        """far moves with the last facing f. -> tail or None"""
        w, g = self.w, self.w.g; far = g.q.pos
        for n in range(pl["n1"] + 1):
            s = self.tab.get((f - 0x800 - self.yaw()) & 0xFFFF)
            if s is None: return None
            q = g.go(L.F.R, *s)
            if max(abs(q.pos[0] - far[0]), abs(q.pos[2] - far[2])) > 30000: break
        else: return None
        far = g.q.pos
        for n in range(pl["n2"] + 2):
            q = g.go(L.F.R, *L.aim(g.t, pl["yaw2"]))
            if max(abs(q.pos[0] - far[0]), abs(q.pos[2] - far[2])) > 30000: break
        else: return None
        return [f"{v:08x}" for v in g.t.log[g.start:] + [L.R | (L.B << 16 if i == 0 else 0) for i in range(8)]]
    def make(self, pl, r0, cam, f=None):
        """-> [(facing, tail)] for f or for every facing that the stick can give"""
        g = self.w.g
        try: g.prefix(pl, r0, cam)
        except RuntimeError: return []
        s, start, last, out = g.t.save(), g.start, getattr(g, "q", None), []; y = self.yaw(); self.last = y
        for k in ([f] if f else self.reach(y)):
            g.t.load(s); g.start = start; g.q = last
            try: t = self.branch(pl, k)
            except RuntimeError: t = None
            if t: out.append((k, t))
        return out
def look(w, tail):
    w.plain.load(w.tail_state(tail, len(tail) - 12)); m = w.plain
    return m.read(LK + 0x0C, 12), [round(v, 3) for v in struct.unpack(">3f", m.read(LK, 12))], m.u16(GM + 0x2E), [round(v, 3) for v in struct.unpack(">3f", m.read(GM + 0x3C, 12))]
if __name__ == "__main__":
    no = int(sys.argv[1]); t0 = time.time(); w = H.World("none"); F = Face(w); pl = plans()[no]; rng = random.Random(no); got, n = {}, 0
    print("ready", round(time.time() - t0), "angles", len(F.tab), "plan", pl["yaw2"], pl["v"], pl["n1"], pl["n2"], flush=True); t0 = time.time()
    while len(got) < 16 and time.time() - t0 < 420:
        cam, r0 = H.cams(rng, H.BASE + 2, 2223, .85), rng.randint(H.BASE + 12, 2223); cam = {k: v for k, v in cam.items() if k < r0}; n += 1
        g = w.g
        for f, t in F.make(pl, r0, cam):
            if f in got and n > 6: continue
            P, foc, face, pos = look(w, t); a = w.play(w.plain.save() if 0 else w.tail_state(t, len(t) - 17), t, cap=1)
            print(n, "asked", hex(f), "got", hex(face), "yaw", hex(F.last), "foc", foc, "pos", pos, a and a["pic"], a and hex(a["end"]), "same foc" if got.get(f, [0, foc])[1] == foc else "OTHER FOC", flush=True)
            if a and face == f: got.setdefault(f, (t, foc, a["pic"], cam, r0, struct.unpack(">3f", P), F.last))
    json.dump(dict(plan=pl, got={k: v for k, v in got.items()}), open(O / f"face.{no}.json", "w")); print("tries", n, "facings", len(got), "seconds", round(time.time() - t0), flush=True)
