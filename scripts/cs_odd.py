"""S-17: heads whose sound buffer is the other one (ti 1) in as many surveyed phases as possible: partners for a console whose menus take one video frame more or less. python scripts/cs_odd.py"""
import collections, glob, json
import cs_lib as S
A = collections.defaultdict(dict)
for g in glob.glob(str(S.D / "heads.*.jsonl")):
    for j in S.done(g):
        if j.get("lv") == 223 and j.get("snd") == 1: A[j["seed"], j["i"]][g.split("heads.")[1].split(".")[0]] = (j["ti"], j["vi"])
for k, v in sorted(A.items(), key=lambda kv: (-sum(x[0] for x in kv[1].values()) / len(kv[1]), kv[0]))[:14]: print(k, len(v), {s: x for s, x in sorted(v.items())})