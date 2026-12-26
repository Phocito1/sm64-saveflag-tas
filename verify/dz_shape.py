"""Does the 0.36 % share hold for blocks shaped like the ones that really land on 0x32D578? python verify/dz_shape.py"""
import json, glob, collections
pool = [bytes.fromhex(x) for x in json.load(open("runs/bs/pool.json"))]
rows = {"0x32d578": set(), "0x32d570": set()}
for g in glob.glob("runs/de/near578.*.jsonl"):
    for l in open(g): j = json.loads(l); r = bytes.fromhex("".join(j["raw"])); rows[j["a"]].add(r[8:40] if j["a"] == "0x32d578" else r[0:32])
def share(name, P, au, rs, db):
    n = len(P); f = sum(d[au] == 0 and d[rs] == 0 and d[db] != 0 for d in P); print(f"{name}: n {n}, audio 0 {sum(d[au]==0 for d in P)/n:.3%}, reset 0 {sum(d[rs]==0 for d in P)/n:.3%}, fit {f} = {f/n:.3%}, expected in same number of rows")
for a, (au, rs, db) in {"0x32d578": (4, 12, 20), "0x32d570": (12, 20, 28)}.items():
    R = rows[a]; print("==", a, len(R), "distinct 32-byte rows")
    share("whole pool", pool, au, rs, db); share("rows seen", R, au, rs, db)
    w2 = collections.Counter(d[8:12].hex() for d in R); print(" third word of the rows:", w2.most_common(6))
    like = [d for d in pool if d[8:11] == b"\0\0\0"]; share("pool, third word 000000xx", like, au, rs, db)
    s = {x for x, c in w2.items() if c > 5}; like = [d for d in pool if d[8:12].hex() in s]; share("pool, third word as in the rows", like, au, rs, db)
    fit = [d for d in pool if d[au] == 0 and d[rs] == 0 and d[db]]; print(" third word of the fitting blocks:", collections.Counter(d[8:12].hex() for d in fit).most_common(8), "third word 000000xx in", sum(d[8:11] == b"\0\0\0" for d in fit), "of", len(fit))
