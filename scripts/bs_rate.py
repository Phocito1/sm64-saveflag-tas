"""S-10: rates from the offline scan (bs_scan.py). python scripts/bs_rate.py [min 1 to write pool.json]"""
import json, sys, collections
import numpy as np
from n64 import ROOT, sym
O = ROOT / "runs/bs"
w = np.load(O / "writes.npy"); J = json.load(open(O / "scan.json")); ev = J["tot"]["eval"]
skip, cnt = w["count"] >> 8, w["count"] & 0xFF
print("evaluations", ev, "distinct writes", len(w), "weighted", int(w["n"].sum()))
ok = w["why"] != 6
short = ok & (cnt == 0)
print("lengths of short single-row writes (distinct address+data):", collections.Counter(w["len"][short].tolist()).most_common(8))
def span(r): return r["dram"], r["dram"] + (r["len"] + (r["count"] >> 8)) * (r["count"] & 0xFF) + r["len"]
hot = collections.Counter()
for d, n in zip(w["dram"][short], w["n"][short]): hot[int(d)] += int(n)
print("hottest", [(hex(a), n) for a, n in hot.most_common(12)])
bank = collections.defaultdict(set); bn = collections.Counter()
for r in w[short]:
    bank[int(r["dram"]) >> 16].add((int(r["dram"]), int(r["pic"]))); bn[int(r["dram"]) >> 16] += int(r["n"])
print("bank: distinct address+picture / weighted count"); print({hex(b): (len(v), bn[b]) for b, v in sorted(bank.items())})
T = {"save flags key byte (S-01)": ([0x2076F0, 0x2076F8, 0x207700, 0x207708], 0x20770B, 1),
     "stage select by code, 32 bytes": ([0x24AF08, 0x24AF18, 0x24AF20], 0x24AF24, 4), "credits block": ([0x33B250], 0x33B250, 8), "debug byte": ([0x32D588], 0x32D58C, 1),
     "sBowserHealth": ([0x3305D8, 0x3305E0, 0x3305E8, 0x3305F0], 0x3305F6, 1)}
lo, le, sk, c = w["dram"].astype(np.int64), w["len"].astype(np.int64), skip.astype(np.int64), cnt.astype(np.int64)
for name, (starts, byte, n) in T.items():
    off = byte - lo; row = le + sk
    cover = ok & (off >= 0) & (off // row <= c) & (off % row < le)
    s = cover & (c == 0) & np.isin(lo, starts)
    print(f"{name}: any write over {byte:#x}: {int(cover.sum())} distinct, {int(w['n'][cover].sum())} weighted; single row from a listed start: {int(s.sum())} distinct, {int(w['n'][s].sum())} weighted, pictures {len(set(w['pic'][s].tolist()))}")
    for r in w[cover][np.argsort(-w["n"][cover].astype(np.int64))][:6]: print("    ", hex(r["dram"]), r["len"], r["count"] & 255, "skip", r["count"] >> 8, "n", r["n"], "pic", J["pics"][r["pic"]][0], "blocks", r["blocks"], "write no", r["idx"], bytes(r["data"]).hex())
near = short & (lo >= 0x246000) & (lo < 0x323000)
print("single-row writes that start in main code: distinct", int(near.sum()), "weighted", int(w["n"][near].sum()), "distinct addresses", len(set(lo[near].tolist())), "pictures", len(set(w["pic"][near].tolist())))
if len(sys.argv) > 1:
    good = short & (w["len"] == 32) & (((lo >= 0x1000) & (lo < 0x1C0000)) | ((lo >= 0x207000) & (lo < 0x38F000)))
    by = {}
    for r in w[good][np.argsort(w["n"][good].astype(np.int64))]:
        if hot[int(r["dram"])] < 3000: by.setdefault(bytes(r["data"]).hex(), int(r["dram"]))
    blocks = sorted(by); print("pool: distinct 32-byte blocks at not-hot addresses in RAM", len(blocks), "all zero in it", sum(set(x) == {"0"} for x in blocks))
    z = collections.Counter()
    for r in w[good]:
        if hot[int(r["dram"])] < 3000: z[sum(int(x) == 0 for x in r["data"].reshape(8, 4).max(axis=1))] += 1
    print("zero words per block (of 8):", dict(sorted(z.items())))
    import random
    random.Random(1).shuffle(blocks); json.dump(blocks, open(O / "pool.json", "w"))
    print("addresses with bank:", collections.Counter(hex(a >> 16) for a in by.values()).most_common(12))
