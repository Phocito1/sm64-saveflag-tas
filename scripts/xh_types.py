"""S-08: where in the row read does the save block come from? Redraws all known places of one head (TOOLING, L2) and looks for the block in the picture."""
import collections, glob, json, random, struct
import xh_lib as H
from xh_lib import L, D, HEAD
from xh_render import Render
rng, w, E, t = random.Random(1), H.Exit(), L.Eval(), None
E.ev.add(*L.P_first()); sid = [i for _, i, _ in H.states(E)[:1]]
while not t:
    x = w.trunk(2260, {2245: 1, 2250: 1, 2256: 4}, rng, 2284); t = x and w.finish(x["dec"], {}, 2284, 2260)
r = Render(w, t); r.many([r.P0] * 2)
J = {}
for g in glob.glob(str(D / f"fplaces.{H.TAG}.*.jsonl")):
    for l in open(g):
        if l.endswith("\n"): j = json.loads(l); J[j["pic"]] = j
J = list(J.values())
S = r.many([bytes.fromhex(j["P"]) for j in J], 180, 212)
for j, s in zip(J, S):
    fb = bytes(640 * 180) + s + bytes(L.FBN - 640 * 212)
    for h in L.cells(E, sid, [fb], [int(j["hits"][0][0], 16)], 1)[:1]:
        b = struct.pack(">12I", *h[5:17]); row = h[2] + 0x1FD808 - L.FB1
        i = fb.find(b[8:24]); k = fb.find(b[20:36])
        print("T", h[4], f"{h[7]:08x}", L.stars(b)[1], "flags at row +", i - row if i >= 0 else None, "stars at row +", k - 12 - row if k >= 0 else None, b.hex() if i < 0 else "", flush=True)
