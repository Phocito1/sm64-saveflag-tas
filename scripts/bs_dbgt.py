"""S-10, RESEARCH ONLY (forced writes, L2): junk over the debug byte (32 bytes at 0x32D588, real pool blocks, uncached store as an RSP write reaches RDRAM), at many different moments of run v3. Does the CPU see it, does the stage select open and go on?
    python scripts/bs_dbgt.py <n words> <first vi> <last vi>  -> runs/bs/dbgt.jsonl"""
import json, pickle, sys, random, collections
from bs_lib import *
n64.DLL = ROOT / "external/n64headless/libn64.dll"; O = ROOT / "runs/bs"
n, v0, v1 = map(int, sys.argv[1:4]); rng = random.Random(21)
pool = [bytes.fromhex(x) for x in json.load(open(O / "pool.json"))]
P = O / (sys.argv[4] + ".pkl") if len(sys.argv) > 4 else O / "v3_5040.pkl"
if not P.exists():
    _, s, e = state_at(sys.argv[5], 5060); pickle.dump((s, e), open(P, "wb"))
s, e = pickle.load(open(P, "rb"))
m = N64(); m.load(s); m.movie(e); st = {}
while m.vi < v1:
    m.frame()
    if m.vi >= v0: st[m.vi] = m.save()
F, out, c = sym("gCurrSaveFileNum"), open(O / ("dbgt.jsonl" if len(sys.argv) < 5 else "dbgt." + sys.argv[4] + ".jsonl"), "w"), collections.Counter()
for i in range(n):
    v = v0 + (i * 37) % (v1 - v0); v = v if v in st else min(st); d = rng.choice(pool)
    m.load(st[v]); m.movie(e); force(m, 0x32D588, d); m.frame()
    cpu = [m.u8(0x8032D58C), m.u8(0x8032D594), m.u8(0x8032D598)]; ram = m.rdram(0x32D580, 0x20).hex()
    sel, t, since = None, m.u32(T), m.vi
    while m.vi < 5420 and m.vi - since < 45:
        m.frame(2); x = m.u32(T)
        if x != t: t, since = x, m.vi
        if m.s16(F) == 4: sel = sel or m.vi
    alive = m.vi - since < 45; k = ("select" if sel else "no select") + (", alive" if alive else ", stops")
    c[k, "cpu sees debug byte" if cpu[0] else "cpu does not", "text flag seen" if cpu[2] else "text flag not seen"] += 1
    out.write(json.dumps(dict(at=v, data=d.hex(), cpu=cpu, ram=ram, kept=ram[16:] == d[:0x18].hex(), sel=sel, kind=k, level=m.s16(LV))) + "\n"); out.flush()
for k, v in c.most_common(): print(v, k)

