"""S-11: draws derail pictures of the short setup with the RIGHT focus. SEARCH ONLY (states and RAM writes, L2). Follows sh_fast.py / ss_draw.py, but every camera place gets the focus that its own play would have
(scripts/ss_foc.py: pan distance and goal place at the R poll), and Mario moves in the walk as in the plan that is drawn. No offline test here: scripts/ss_live2.py reads the strips.
    python scripts/ss_draw3.py <seconds> <seed> [check n]      -> runs/ss/strips.<seed>.bin/.jsonl  rows [pic, R poll, camera presses, place, offset, length, plan number, focus]"""
import collections, json, random, struct, sys, time, zlib
import sh_lib as H
from sh_lib import L, D
from sh_render import Quick, LK, f4, FBS
from n64 import sym
import ss_foc as FO
from ss_face import plans, Face
secs, seed = float(sys.argv[1]), int(sys.argv[2]); NP = 6; O = L.P.ROOT / "runs/ss"; A, B = 160, 208; R0, R1 = H.BASE + 12, 2223
rng, w, no = random.Random(seed), H.World("none"), seed % NP; F, pl = Face(w), plans()[no]; m = w.plain
class Q3(Quick):
    def many(self, xs, a=A, b=B):
        out = []
        for P, foc in xs: self.foc = foc; out += super().many([P], a, b)
        return out
def cams2(a, b, p):
    c = H.cams(rng, a, b, p)
    if rng.random() < .3:
        for _ in range(rng.randint(1, 3)): c[rng.randint(a, b - 1)] = 4
    if rng.random() < .6:
        for _ in range(rng.randint(1, 3)):
            q = rng.randint(a, b - 1)
            for i in range(q, min(b, q + rng.choice((1, 2, 3, 4, 6, 8)))): c[i] = c.get(i, 0) | 0x10
    return c
while True:                                                 # template: one real input of this plan
    cam, r0 = {}, rng.randint(R0, R1); cam = {k: v for k, v in H.cams(rng, H.BASE + 2, r0, .85).items() if k < r0}; t = F.make(pl, r0, cam)
    if t and w.play(w.tail_state(t[0][1], len(t[0][1]) - 17), t[0][1], cap=1): break
tail = t[0][1]; tl = FO.timeline(w, tail, r0 + 53 - 2); tl0 = FO.timeline(w, tail); md = FO.Model(m, tl0); r = Q3(w, tail); base, best = r.foc, None
END = min(range(2287, 2294), key=lambda p: abs(tl0[p]["foc"][0] - float(base[0])))
FO.END = END; s = tl[r0 + 54]; ref = md.run(s["p"], s["pan"], s["cpos"][0] - s["M"][0], s["cpos"][2] - s["M"][2], None, s["foc"][::2])
print("plan", no, pl["yaw2"], pl["v"], "focus poll", END, "off", [round(float(base[i]) - tl0[END]["foc"][i], 2) for i in range(3)], "model off", round(ref[1] - float(base[0]), 2), round(ref[2] - float(base[2]), 2), flush=True)
def focus(p, pan, cx, cz, foc):
    x = md.run(p, pan, cx, cz, None, foc); return f4(float(base[0]) + x[1] - ref[1]), base[1], f4(float(base[2]) + x[2] - ref[2])
def point(): q = FO.look2(m); return m.read(LK + 0x0C, 12), focus(q["p"], q["pan"], q["cpos"][0] - q["M"][0], q["cpos"][2] - q["M"][2], q["foc"][::2])
ARR = (L.C.c_uint32 * 400000)(*([r.stick] * 400000)); w.m.d.n64_movie(ARR, len(ARR))
print("template check", H.pic(bytes(640 * A) + r.many([(r.P0, base)] * 2)[1] + bytes(L.FBN - 640 * B)), w.play(w.tail_state(tail, len(tail) - 17), tail, cap=1)["pic"], flush=True); w.m.d.n64_movie(ARR, len(ARR)); r = Q3(w, tail); w.m.d.n64_movie(ARR, len(ARR))
w.m.dma_log(False); m.dma_log(False)                        # else the log of the core grows without end
seen, n, lap, say, t0 = set(), collections.Counter(), collections.Counter(), 0, time.time()
def walk():
    first = {k: c for k, c in cams2(H.BASE + 2, R1, .85).items() if k < R0 - 1}; g, v = w.g, []
    g.t.load(g.s); g.start = len(g.t.log); w.leg(pl, 9999, first, H.BASE, R0 - 1); s, start = g.t.save(), g.start
    for b in range(4):
        cam = {**first, **{k: c for k, c in cams2(H.BASE + 2, R1, .85).items() if k >= R0 - 1}}; g.t.load(s); g.start = start
        for q in range(R0, R1 + 1):
            v.append((q, {k: c for k, c in cam.items() if k < q}, *point()))
            if q < R1: w.leg(pl, 9999, cam, q - 1, q)
    return v
def full(x): return bytes(640 * A) + x + bytes(L.FBN - 640 * B)
if len(sys.argv) > 4:                                       # check: drawn picture against the real play
    ok = c = 0
    while c < int(sys.argv[4]):
        x = rng.choice(walk()); k = H.pic(full(r.many([x[2:]])[0])); t = F.make(pl, x[0], x[1])
        if not t: continue
        a = w.play(w.tail_state(t[0][1], len(t[0][1]) - 17), t[0][1], cap=1); st = w.tail_state(t[0][1], len(t[0][1]) - 12); P = m.read(LK + 0xC, 12); w.m.d.n64_movie(ARR, len(ARR)); r = Q3(w, tail); w.m.d.n64_movie(ARR, len(ARR)); c += 1; ok += bool(a) and a["pic"] == k
        print(k, a and a["pic"], "SAME" if a and a["pic"] == k else "other", "place same", P == x[2], x[0], x[1], flush=True)
    print("same", ok, "of", c); sys.exit()
binf, idx = open(O / f"strips.{seed}.bin", "ab"), open(O / f"strips.{seed}.jsonl", "a"); pos = binf.tell()
while time.time() - t0 < secs:
    if time.time() - say > 60: say = time.time(); print(round(say - t0), dict(n), {k: round(v) for k, v in lap.items()}, flush=True)
    t = time.time()
    try: v = walk()
    except RuntimeError: n["walk failed"] += 1; continue
    u = []
    for x in v:
        if any(c & 16 and i > x[0] - 9 for i, c in x[1].items()): continue        # the camera still flies back from an R hold: the place at the next poll is another one
        k = (x[2], x[3][0], x[3][2])
        if k not in seen: seen.add(k); u.append(x)
    lap["walk"] += time.time() - t; t = time.time()
    for x, s in zip(u, r.many([x[2:] for x in u])):
        f = full(s); h = hash(f[640 * 164:640 * 200]); n["pictures"] += 1
        if h in seen: n["same picture"] += 1; continue
        seen.add(h); z = zlib.compress(f[640 * A:640 * 202], 1)
        idx.write(json.dumps([H.pic(f), x[0], {str(a): b for a, b in x[1].items()}, x[2].hex(), pos, len(z), no, [float(c) for c in x[3]]]) + "\n"); pos += len(z); binf.write(z)
    idx.flush(); binf.flush(); lap["draw"] += time.time() - t
print("RESULT", seed, dict(n), {k: round(v) for k, v in lap.items()}, flush=True)
