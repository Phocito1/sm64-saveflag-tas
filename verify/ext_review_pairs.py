"""Skeptic recount of the N-06 pairing arms from the raw pickles. No emulator; own scoring, only the prediction files and DMA lists are used.
    python verify/ext_review_pairs.py > runs/ext_review/pairs.txt
Checks: were pairs and predictions written before the first pair was played? was the same input played before? how good are predictions
that ignore the picture or ignore the sound? how much is left when repeats and the most common outcomes are removed?"""
import collections
import json
import pathlib
import pickle
import random
import time
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "runs/pair"
J = lambda f: [json.loads(l) for l in open(D / f)]
AUDIO_LOADS = {(0x364C20, 0xFC0), (0x32B260, 0x1000)}


def outcome(path):
    """(derail, list end, first write after the first oversized DMA) from the ares DMA list"""
    r = pickle.load(open(path, "rb"))
    if not r["derail"]:
        return False, None, None, None
    log = [x for x in r["pre"]["dma"] if (x[1], x[2]) not in AUDIO_LOADS]
    k = next((i for i, x in enumerate(log) if x[4] == 255 and not x[0] and x[2] == 0x380), None)
    end = log[k][1] if k is not None else None
    if k is None:
        k = next((i for i, x in enumerate(log) if x[4]), len(log))
    wr = [(x[1], x[3] + 8, x[4]) for x in log[k:] if x[0]]
    return True, end, wr[0] if wr else None, tuple(wr[:6])


played = collections.defaultdict(list)                       # input -> earlier runs from power-on
for f in D.glob("*.jsonl"):
    if f.stem.endswith("_pairs") or f.stem.endswith("_pred"):
        continue
    d = D / f.stem
    if not d.is_dir():
        continue
    for j in J(f.name):
        if "tail" in j and (d / f"{j['name']}.pkl").exists():
            played[tuple(j["tail"])].append((f.stem, j["name"]))
for arm in "AB":
    pairs, pred = J(f"{arm}_pairs.jsonl"), {q["name"]: q for q in J(f"{arm}_pred.jsonl")}
    t = lambda p: time.strftime("%H:%M:%S", time.localtime(p.stat().st_mtime))
    pk = sorted((D / f"{arm}_pairs").glob("*.pkl"), key=lambda p: p.stat().st_mtime)
    print(f"\nARM {arm}: pairs file {t(D / f'{arm}_pairs.jsonl')}, predictions {t(D / f'{arm}_pred.jsonl')}, first pair result {t(pk[0])}, last {t(pk[-1])}")
    dup = [(j["name"], played[tuple(j["tail"])]) for j in pairs if tuple(j["tail"]) in played]
    print("pairs whose exact input had been played before", len(dup), dup[:4], "| distinct inputs", len({tuple(j["tail"]) for j in pairs}))
    rows = []
    for j in pairs:
        q = pred[j["name"]]
        de, end, w, wl = outcome(D / f"{arm}_pairs" / f"{j['name']}.pkl")
        snd = outcome(D / j["snd"][0] / f"{j['snd'][1]}.pkl")
        pic = outcome(D / j["pic"][0] / f"{j['pic'][1]}.pkl")
        p = tuple(q["wr"][0]) if q["wr"] else None
        rows.append(dict(name=j["name"], pic=tuple(j["pic"]), snd=tuple(j["snd"]), end=end, w=w, wl=wl, p=p, pe=q["end"], s=snd, c=pic, derail=de))
    n = len(rows)
    ok = [r for r in rows if r["w"] == r["p"]]
    print("derailed", sum(r["derail"] for r in rows), "first write right", len(ok), "list end right", sum(r["end"] == r["pe"] for r in rows))
    print("rule 'same write as the run that gave the SOUND' (picture ignored)", sum(r["s"][2] == r["w"] for r in rows))
    print("rule 'same write as the run that gave the PICTURE' (sound ignored)", sum(r["c"][2] == r["w"] for r in rows))
    top = collections.Counter(r["w"] for r in rows).most_common(6)
    print("most common real outcomes", [(None if k is None else (hex(k[0]), hex(k[1])), v) for k, v in top], "distinct first writes", len({r["w"] for r in rows}))
    act = [r for r in rows if r["w"]]
    print("real run writes:", len(act), "right", sum(r["w"] == r["p"] for r in act), "| predicted a write and right", sum(r["w"] == r["p"] for r in rows if r["p"]), "of", sum(1 for r in rows if r["p"]))
    common = {k for k, v in top}
    rare = [r for r in act if r["w"] not in common]
    print("real writes outside the 6 most common outcomes:", len(rare), "right", sum(r["w"] == r["p"] for r in rare))
    for lo, hi, nm in ((0x8000, 0x400000, "0x8000 to 4 MB"),):
        z = [r for r in act if lo <= r["w"][0] < hi]
        print(nm, len(z), "right", sum(r["w"] == r["p"] for r in z), [(hex(r["w"][0]), hex(r["w"][1]), None if not r["p"] else hex(r["p"][0])) for r in z])
        z = [r for r in rows if r["p"] and lo <= r["p"][0] < hi]
        print("  predicted there", len(z), "right", sum(r["w"] == r["p"] for r in z))
    grp = collections.defaultdict(list)
    for r in rows:
        grp[r["end"], r["w"]].append(r["w"] == r["p"])
    print("distinct (end, write)", len(grp), "share of distinct ones fully right", sum(all(v) for v in grp.values()), "| distinct pictures", len({r["pic"] for r in rows}), "distinct sounds", len({r["snd"] for r in rows}))
    diff = [r for r in rows if r["s"][2] != r["w"] and r["c"][2] != r["w"]]
    print("pairs where BOTH simple rules are wrong:", len(diff), "model right", sum(r["w"] == r["p"] for r in diff))
    full = random.Random(5)
    c = sum(full.choice(rows)["w"] == full.choice(rows)["p"] for _ in range(20000)) / 20000
    print("shuffled agreement", round(c, 3))
