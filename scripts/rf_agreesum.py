"""S-12: summary of rf_agree.py.  python scripts/rf_agreesum.py <head> [seed]"""
import collections, json, sys, glob
h, seed = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "1"
Q = {g.replace("\\", "/").split("/")[-1].split(f"agree.{h}.")[1].split(".")[0]: [json.loads(l) for l in open(g)] for g in glob.glob(f"runs/rf/agree.{h}.*.{seed}.jsonl")}
S = [s for s in ("rr", "ri", "ir", "ii", "ii8") if s in Q] + sorted(set(Q) - {"rr", "ri", "ir", "ii", "ii8"})
n = min(len(Q[s]) for s in S)
print("head", h, "inputs", n, "derails with a list end", {s: sum(bool(q["s"]) for q in Q[s][:n]) for s in S}, "s per play", {s: round(sum(q["sec"] for q in Q[s]) / len(Q[s]), 2) for s in S})
for name, i in (("same list end", 0), ("same RSP state", 1), ("same note hash", 2)):
    for a in S:
        print(f"{name:16s} {a:4s}", {b: sum(bool(x["s"] and y["s"]) and x["s"][:i + 1] == y["s"][:i + 1] if i == 0 else bool(x["s"] and y["s"]) and x["s"][0] == y["s"][0] and x["s"][i] == y["s"][i] for x, y in zip(Q[a][:n], Q[b][:n])) for b in S})
five = [s for s in S if s in ("rr", "ri", "ir", "ii", "ii8")]
print("list end equal in all five", sum(len({q["s"] and q["s"][0] for q in x}) == 1 for x in zip(*[Q[s][:n] for s in five])), "in ii, ir, ii8", sum(len({q["s"] and q["s"][0] for q in x}) == 1 for x in zip(*[Q[s][:n] for s in ("ir", "ii", "ii8")])))
print("ends", {s: collections.Counter(q["s"][0] for q in Q[s] if q["s"]).most_common(5) for s in S}, "vi", {s: collections.Counter(q["vi"] for q in Q[s]).most_common(3) for s in S})
