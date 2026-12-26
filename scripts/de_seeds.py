"""S-13, offline (L2 model): S-11's stored pictures (read only) against the ii8 sound states and list ends. Keeps writes of 32 bytes into 0x310000-0x34B000 whose DATA would fit at 0x32D578
(byte 4 = 0: audio off, byte 12 = 0: no reset, byte 20 not 0: debug byte), wherever they land.      python scripts/de_seeds.py <seconds> <threads> <k> <n>      -> runs/de/seeds578.<k>.jsonl"""
import sys
import de_guide2 as G
from de_guide2 import *
if __name__ == "__main__":
    secs, th, k, nn = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); E = evaluator(); LIM = float(sys.argv[5]) if len(sys.argv) > 5 else 1e-3; PR, S, X = pairs(E, "ii8", LIM); PR = [(i, st, {e: p for e, p in en.items() if p < 1e-3 or LIM >= 1e-3}) for i, st, en in PR]; t0, n, say, out = time.time(), collections.Counter(), 0, open(OD / f"seeds578.{sys.argv[5] if len(sys.argv) > 5 else str()}{k}.jsonl", "a")
    print("pairs", sum(len(p[2]) for p in PR), "covered", round(sum(sum(p[2].values()) for p in PR), 3), flush=True)
    files = sorted(glob.glob(str(O / "strips.13*.jsonl")), reverse=True); jobs = []
    for p in files:
        rows = [json.loads(l) for l in open(p) if l.endswith("\n")]; jobs += [(p, rows[a:a + 256]) for a in range(0, len(rows), 256)]
    random.Random(5).shuffle(jobs); jobs = jobs[k::nn]; print("batches", len(jobs), flush=True)
    for z, (p, g) in enumerate(jobs):
        b = open(p.replace(".jsonl", ".bin"), "rb"); fb = []
        for q in g: b.seek(q[4]); fb.append(full(zlib.decompress(b.read(q[5]))))
        n["pictures"] += len(g)
        for i, st, en in PR:
            n["eval"] += len(en) * len(g)
            for x in dewrites(E, [i], fb, sorted(en), th, 0x310000, 0x34B000):
                n["events"] += 1
                ft = fit(x)
                if not ft: continue
                TT = min(ft, key=lambda v: abs(v - x[3]))
                q = g[x[1]]; n["fit"] += 1; n["fit < 0x1000"] += abs(x[3] - TT) < 0x1000; n["fit < 0x100"] += abs(x[3] - TT) < 0x100; n["PLACE"] += x[3] == TT
                out.write(json.dumps(dict(tg=TT, pic=q[0], r0=q[1], cam=q[2], P=q[3], no=q[6], foc=q[7], st=st, end=x[2], addr=x[3], len=x[4], w=en[x[2]])) + "\n")
        if time.time() - say > 30: say = time.time(); out.flush(); print(round(say - t0), z, dict(n), flush=True)
        if time.time() - t0 > secs: break
    print("RESULT", round(time.time() - t0), z + 1, "of", len(jobs), dict(n))
