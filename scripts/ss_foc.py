"""S-11: exact focus of the derail picture for a camera place, from the pan distance at the R poll (camera.c pan_ahead_of_player and update_lakitu). TOOLING. python scripts/ss_foc.py test <plan>"""
import json, random, struct, sys, time
import numpy as np
import sh_lib as H
from sh_lib import L, D
from ss_face import *
from n64 import symbols
S = symbols(); PAN, CAM = S["sPanDistance"], S["gCamera"]; END = 2292
rd = lambda m, a, n=3: struct.unpack(">%df" % n, m.read(a, 4 * n))
def look2(m): c = m.u32(CAM); return dict(p=m.polls, cpos=rd(m, c + 16), cfoc=rd(m, c + 4), P=rd(m, LK + 0xC), foc=rd(m, LK), M=rd(m, GM + 0x3C), f=m.u16(GM + 0x2E), a=m.u32(GM + 0xC), pan=rd(m, PAN, 1)[0])
def timeline(w, tail, a=2239 + 5):
    """one record per poll of a real play"""
    m = w.plain; w.tail_state(tail, a - H.HEAD); out = {}
    while m.polls <= END + 1:
        q = look2(m); out[q["p"]] = q; p = m.polls
        while m.polls == p: m.frame()
    return out
class Model:
    def __init__(self, m, tl):
        self.tl, self.s = tl, np.frombuffer(m.read(0x80386000, 0x5000), ">f4").astype(float); self.t = np.frombuffer(m.read(0x8038B000, 0x802), ">u2").astype(int)
    sin = lambda self, a: self.s[(a & 0xFFFF) >> 4]
    cos = lambda self, a: self.s[((a & 0xFFFF) >> 4) + 1024]
    def atan(self, y, x):
        t = lambda a, b: int(self.t[int(a / b * 1024 + .5)]) if b else int(self.t[0])
        if x >= 0:
            if y >= 0: r = t(x, y) if y >= x else 0x4000 - t(y, x)
            else: y = -y; r = 0x4000 + t(y, x) if y < x else 0x8000 - t(x, y)
        else:
            x = -x
            if y < 0: y = -y; r = 0x8000 + t(x, y) if y >= x else 0xC000 - t(y, x)
            else: r = 0xC000 + t(y, x) if y < x else -t(x, y)
        return r & 0xFFFF
    def run(self, r0, pan, cx, cz, facing=None, foc=None):
        """pan after poll r0 (movie count + shift), goal place of the camera relative to Mario (it moves with him). -> (pan at END, x, z of the focus). Mario's places come from the template"""
        x, z = foc or self.tl[r0]["foc"][::2]; k = None
        for p in range(r0 + 1, END + 1):
            q = self.tl[p]; M = q["M"]; M0 = self.tl[p - 1]["M"]; dx, dy, dz = M[0] - M0[0] - cx, M[1] - self.tl[p - 1]["cpos"][1], M[2] - M0[2] - cz
            d, y = (dx * dx + dy * dy + dz * dz) ** .5, self.atan(dz, dx); f = q["f"]
            if facing is not None and abs(M[0]) > 100000 and p < END: f = f & ~15 | (facing & 15)
            v = self.sin(0xC00) * d; a, b = v * self.sin(f), v * self.cos(f); t = b * self.sin(-y) + a * self.cos(-y)
            if q["a"] == 0x03000888: t = -t
            pan += (t - pan) * .025; gx, gz = M[0] + pan * self.cos(y), M[2] - pan * self.sin(y); x += (gx - x) * .8; z += (gz - z) * .8
        return pan, x, z
if __name__ == "__main__":
    w = H.World("none"); F = Face(w); pl = plans()[int(sys.argv[2])]; rng = random.Random(77); tl = md = None; n = 0; t0 = time.time()
    while n < 14 and time.time() - t0 < 80:
        cam, r0 = H.cams(rng, H.BASE + 2, 2223, .85), rng.randint(H.BASE + 12, 2223); cam = {k: v for k, v in cam.items() if k < r0}; r = F.make(pl, r0, cam)
        if not r: continue
        T = timeline(w, r[0][1], r0 + 53 - 2); n += 1
        if not md:
            md = Model(w.plain, timeline(w, r[0][1])); print("template r0", r0, {p: hex(q["a"]) for p, q in md.tl.items() if q["a"] != md.tl.get(p - 1, q)["a"]})
        for d in (1,):
            q = T[r0 + 53 + d]; g = md.run(q["p"], q["pan"], q["cpos"][0] - q["M"][0], q["cpos"][2] - q["M"][2], r[0][0], q["foc"][::2]); e = T[END]
            print(r0, "facing", hex(r[0][0]), "cpos", [round(v, 1) for v in q["cpos"]], "end", [round(v, 1) for v in e["cpos"]], "pan", round(e["pan"], 3), round(g[0], 3), "foc", [round(e["foc"][i], 1) for i in (0, 2)], [round(v, 1) for v in g[1:]], "M same", e["M"] == md.tl[END]["M"], "y", round(q["cpos"][1] - md.tl[q["p"]]["cpos"][1], 2), flush=True)
