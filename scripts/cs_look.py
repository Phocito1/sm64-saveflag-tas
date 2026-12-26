import json
import cs_lib as S
from cs_lib import F, sym
import glob
q = None
for g in glob.glob("runs/rf/cams.*.jsonl"):
    for l in open(g):
        j = json.loads(l)
        if j.get("root") == "ef9bb79a": q = q or j
print("ef9b camera", q["pic"], q["r0"], q["cam"], q["fam"])
print("head end", [f"{v:08x}" for v in F.H0[2215:]])
t = [int(v, 16) for v in json.loads(open("runs/rf/hits.603.jsonl").readline())["tail"]]; print("tail", [f"{v:08x}" for v in t])
c = S.Con("cm0"); st = c.base(F.H0, F.HEAD, "cm0"); c.set("cm0"); c.load(st); m = c.m; m.movie(F.H0 + [0] * 300); G = sym("gMarioStates")
for _ in range(12):
    print(m.vi, m.polls, hex(m.u32(G + 12)), m.u16(G + 0x18), [round(m.f32(G + 0x3C + 4 * i), 1) for i in range(3)], round(m.f32(G + 0x54), 1), [round(m.f32(sym("gLakituState") + 0xC + 4 * i), 1) for i in range(3)], flush=True); m.frame(4)
