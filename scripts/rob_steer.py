"""S-03 step 4: late C-down patterns on known tails (runs/rob/tails*.jsonl) in another setup. SEARCH ONLY (save states made inside this same setup, L2).
    python scripts/rob_steer.py <setup> <tails.jsonl> <out prefix> <seconds> <seed> [vk|rob]
Head (polls before 2249) is played from power-on in this setup. Patterns are walked as a tree with states, so shared beginnings are played once.
Every derail: list end, first writes; a change of the save block 0x207700..0x20772F is a hit. Resumable: finished tails are skipped."""
import collections
import json
import pathlib
import pickle
import random
import sys
import time
from rob_lib import console, sym, HEAD, R
import m64lib

setup, src, pre, seconds, seed = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), int(sys.argv[5])
m = console(setup, sys.argv[6] if len(sys.argv) > 6 else "rob", log=False)
head, t0, CD, n = m64lib.headset()[:HEAD], time.time(), 0x00040000, collections.Counter()
out = pathlib.Path(f"{pre}.{seed}.jsonl")
done = set()
for g in out.parent.glob(pathlib.Path(pre).name + ".*.jsonl"):
    done |= {json.loads(l)["id"] for l in open(g) if '"ends"' in l and l.endswith("\n")}
hs = pathlib.Path(f"runs/rob/head_{setup.replace(':', '_').replace('=', '')}.state")       # state at poll 2248, made by this setup itself
if hs.exists():
    base = pickle.loads(hs.read_bytes())
    m.frame()
    m.load(base)
else:
    m.movie(head + [R] * 100)
    while m.polls < HEAD - 1:
        m.frame()
    base = m.save()
    hs.write_bytes(pickle.dumps(base))
print("head done", round(time.time() - t0), "s, vi", m.vi, "timer", m.u32(sym("gGlobalTimer")), flush=True)


def load(st):
    m.load(st)
    m.d.n64_rob_reset()


def until(p):
    v = m.vi
    while m.polls < p and m.vi < v + 4 * max(p, 1) and m.vi < v + 6 * (p - HEAD + 20):       # a stopped game never polls again
        m.frame()
    return m.polls >= p


def end(e):
    """play to the first odd DMA -> (list end, writes [(address, bytes, rows - 1, task)], changed, block)"""
    m.movie(e + [R] * 400)
    m.dma_log(True)
    save, first, bad, wr, left = m.rdram(0x207700, 0x30), None, {}, [], 5
    v0 = m.vi
    while m.vi < v0 + 60 and (m.polls < len(e) + 6 or first is not None):
        m.frame()
        for x in m.dma_log(True):
            if x[4] and x[7] not in bad:
                bad[x[7]] = len(bad)
                if first is None:
                    first = x[1] if x[4] == 255 and x[2] == 0x380 and not x[0] else 0
            if x[0] and x[7] in bad and len(wr) < 60:
                wr.append((x[1], x[3] + 8, x[4], bad[x[7]]))
        if first is not None:
            left -= 1
            if left < 0 or left < 4 and m.rdram(0x207700, 0x30) == save:
                now = m.rdram(0x207700, 0x30)
                return first, wr, now != save, now
    return None


jobs = [json.loads(l) for l in open(src) if l.endswith("\n")]
random.Random(seed).shuffle(jobs)
while time.time() - t0 < seconds:
    j = next((q for q in jobs if q["id"] not in done), None)
    if j is None:
        jobs = [json.loads(l) for l in open(src) if l.endswith("\n")]
        if all(q["id"] in done for q in jobs):
            break
        continue
    done.add(j["id"])
    tail = [int(v, 16) for v in j["tail"]]
    L, ends, outs = len(tail), collections.Counter(), collections.Counter()
    load(base)
    m.movie(head + tail + [R] * 400)
    if not until(HEAD + L - 18):
        print('skipped', j['id'], 'stops before the pattern window', flush=True)
        continue
    lo, hi = L - 17, L - 8

    def walk(st, k, t, pat, here=True):
        """st = state before tail index k may be changed"""
        if time.time() - t0 > seconds:
            return
        if k > hi:
            if not here:
                load(st)
            a = end(head + t)
            n["runs"] += 1
            if a is None:
                return
            n["derails"] += 1
            ends[hex(a[0])] += 1
            outs[json.dumps([hex(a[0])] + [[hex(x[0]), *x[1:]] for x in a[1][:2]])] += 1
            if a[2]:
                aimed = [x for x in a[1] if x[2] == 0 and 0x2076D8 <= x[0] < 0x207730]
                fl = int.from_bytes(a[3][8:12], "big")
                n["save block changed"] += 1
                n["aimed"] += bool(aimed)
                n["key bit"] += bool(aimed and fl & 0xF0)
                with open(out, "a") as f:
                    f.write(json.dumps(dict(HIT=[[hex(x[0]), *x[1:]] for x in aimed], setup=setup, base=j["id"], late=pat, end=hex(a[0]), flags=f"{fl:08x}", save=a[3].hex(),
                                            wr=[[hex(x[0]), *x[1:]] for x in a[1][:8]], tail=[f"{v:08x}" for v in t])) + "\n")
                print("HIT" if aimed else "changed", j["id"], pat, hex(a[0]), f"{fl:08x}", [(hex(x[0]), *x[1:]) for x in a[1][:3]], flush=True)
            return
        # no press at k; here = the machine is still at st, so no load is needed
        if not here:
            load(st)
        m.movie(head + t + [R] * 400)
        v = m.vi
        while m.polls < HEAD + k and m.vi < v + 12:       # derailed already: play the leaf once, the rest of this branch cannot matter
            m.frame()
        if m.polls < HEAD + k:
            n['stopped early'] += 1
            return
        s2 = m.save()
        walk(s2, k + 1, t, pat)
        if not pat or pat[-1] < k - 1:
            u = list(t)
            u[k] |= CD
            walk(s2, k + 1, u, pat + [k], False)       # entry k is not used before s2

    walk(m.save(), lo, tail, [])
    if time.time() - t0 > seconds:
        break
    with open(out, "a") as f:
        f.write(json.dumps(dict(id=j["id"], setup=setup, ends=dict(ends), outs=dict(outs.most_common(80)))) + "\n")
    print(round(time.time() - t0), j["id"], dict(n), "distinct outcomes", len(outs), "ends", dict(ends.most_common(6)), "our end", j["end"], flush=True)
print("RESULT", setup, seed, dict(n), round(time.time() - t0), "s", flush=True)
