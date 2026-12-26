"""RESEARCH ONLY (L2: poked picture command, save states). One clean 256-row write at a random address, on the trigger that otherwise SURVIVES
(runs/rsp_survivor.json, input only up to the poke). So here "alive" and "ended" mean something.

    python scripts/big_surv.py <image: natural|zero|imem|slide> <seed> <n> <out.jsonl> [lo hi]
lo hi: optional hex range for the write address (24 bit, may pass 0x1000000 = wrap). Sentinel every 25 trials, restart on a broken picture engine.
"""
import json
import os
import random
import sys

from big_lib import *  # noqa: F403

kind, seed, n, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
lo, hi = (int(v, 16) for v in sys.argv[5:7]) if len(sys.argv) > 6 else (0xE02000, 0x1400000)
b, rng = Big(RUNS / "rsp_survivor.json", start=2248), random.Random(seed)
SEQ = sym("sCreditsSequence")
HARMLESS, J = 0x24010001, 0x08092BF7    # addiu at,zero,1 and j 0x8024afdc: both are pairs of odd pixels
go = lambda d: b.go(d, vis=150, stop_frozen=40)


def ended(r):
    return SEQ <= int(r["cred"], 16) < SEQ + 0x200 or r["lvl"] == 25 or (r["op"] in ("17", "15") and r["dt"] > 0)


f, ref, batch, done, end, alive, big_n = open(out, "a"), go(None), [], 0, 0, 0, 0
for t in range(n + 1):
    if t % 25 == 0 or t == n:
        if go(None) != ref:
            print("sentinel failed at", t, "dropping", len(batch), flush=True)
            f.close()
            os.execv(sys.executable, [sys.executable, __file__, kind, str(seed + 100), str(n - done), out] + sys.argv[5:7])
        for v in batch:
            print(json.dumps(v), file=f, flush=True)
        done, batch = done + len(batch), []
        if t == n:
            break
    A = rng.randrange(lo, hi) & 0xFFFFF8
    ob = rng.randrange(0, 0x1000) & ~7
    if kind == "natural":
        d = b.image(handler=0x825C, w1=A, seg=0, out=ob)
    elif kind == "slide":
        d = bytearray(HARMLESS.to_bytes(4, "big") * 1024)
        p = rng.randrange(0, 1022) * 4
        if 0x320 <= p + 8 and p < 0x3C0 or p < 0x120:    # keep out of the table, the settings and the command
            p = 0x800
        d[p:p + 8] = J.to_bytes(4, "big") + HARMLESS.to_bytes(4, "big")
        d = b.image(d, w0=0x01000000, handler=0x825C, w1=A, seg=0, out=ob)
    else:
        d = b.image(bytes(0x1000), w0=0x01000000, handler=0x825C, w1=A, out=ob | (0x1000 if kind == "imem" else 0))
    w, r = go(d)
    big = [e for e in w if e[4] == 255]
    th = b.threads()
    r.update(kind=kind, A=big[0][1] if big else None, sp=big[0][2] if big else None, end=ended(r), alive=r["frozen"] < 20, faulted=th["faulted"],
             game=th["game"], cpu=th["cpu"][1])
    big_n += bool(big)
    end += r["end"]
    alive += r["alive"]
    if r["end"]:
        print("END STATE", json.dumps(r), flush=True)
    batch.append(r)
print("RESULT", kind, seed, "trials", n, "big", big_n, "ended", end, "alive", alive)
