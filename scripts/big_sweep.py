"""RESEARCH ONLY (L2: poked picture command, save states). Random write addresses for one clean 256-row write in the natural silent derail.

    python scripts/big_sweep.py <image: natural|zero> <seed> <n> <out.jsonl>
Every 20 trials the untouched state is run as a sentinel; if it changed (the RDP model can crash for good) the last batch is dropped and the
process restarts itself with the next seed.
Handler 0x825C (inside SAVEBUFF): address = command word 1 + segment entry. Addresses are uniform over those that touch RDRAM below 4 MB.
"""
import json
import random
import sys

from big_lib import *  # noqa: F403

kind, seed, n, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
b, rng = Big(), random.Random(seed)
words = {bytes(b.picture[i:i + 4]) for i in range(0, 0x1000, 4)}
f = open(out, "a")
end = bad = done = 0
batch, ref = [], b.go(None, vis=60, stop_frozen=12)
SEQ = sym("sCreditsSequence")


def ended(r):
    return SEQ <= int(r["cred"], 16) < SEQ + 0x200 or r["lvl"] == 25 or (r["op"] in ("17", "15") and r["dt"] > 0)


for t in range(n):
    if t % 20 == 0:
        if b.go(None, vis=60, stop_frozen=12) != ref:
            print("sentinel failed at", t, "dropping", len(batch), flush=True)
            import os
            f.close()
            left = n - done
            os.execv(sys.executable, [sys.executable, __file__, kind, str(seed + 100), str(left), out])
        for v in batch:
            print(json.dumps(v), file=f, flush=True)
        done += len(batch)
        batch = []
    A = rng.randrange(0xE02000, 0x1400000) & 0xFFFFF8
    out_buf = rng.randrange(0, 0x1000) & ~7
    if kind == "zero":
        d = b.image(bytes(0x1000), handler=0x825C, w0=0x01000000, w1=A, out=out_buf)
    else:
        d = b.image(handler=0x825C, w1=A, seg=0, out=out_buf)
    w, r = b.go(d, vis=60, stop_frozen=12)
    big = [e for e in w if e[4] == 255]
    r.update(kind=kind, A=big[0][1] if big else None, sp=big[0][2] if big else None, n=len(w))
    if not big:
        bad += 1
    th = b.threads()
    pc = int(th["game"][1], 16)
    r["thr"] = {k: v for k, v in th.items() if k != "cpu"}
    r["pc_from_picture"] = pc.to_bytes(4, "big") in words
    if ended(r):
        end += 1
        print("END STATE", json.dumps(r), flush=True)
    batch.append(r)
print("RESULT", kind, seed, "trials", n, "ended", end, "no big write", bad)
