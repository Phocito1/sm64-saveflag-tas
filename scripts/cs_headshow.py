"""Heads whose audio buffer number at poll 290 agrees over the settings given.  python scripts/cs_headshow.py cm0,cm733,..."""
import collections, glob, json, sys
import cs_lib as S
W = sys.argv[1].split(","); H = collections.defaultdict(dict)
for g in glob.glob(str(S.D / "heads.*.jsonl")):
    for j in S.done(g): H[j["seed"], j["i"]][g.replace("\\", "/").split("/")[-1].split(".")[1]] = j
out = [(sum(v[s]["ti"] for s in W), max(v[s]["vi"] for s in W), k, [v[s]["ti"] for s in W], [v[s]["vi"] for s in W], [v[s]["rd"][0] for s in W]) for k, v in H.items() if all(s in v and v[s]["lv"] == 223 and v[s]["snd"] == 1 for s in W)]
print("heads", len(out))
for x in sorted(out)[:30]: print(x)