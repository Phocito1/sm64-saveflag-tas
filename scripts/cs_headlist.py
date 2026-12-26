"""next menu heads to survey: those of S-12 with the right length (level 16 at poll 223) and headset"""
import glob, json, sys
import cs_lib as S
sys.argv = sys.argv[:1]
import rf_headrank as Q
had = {(j["seed"], j["i"]) for g in glob.glob(str(S.D / "heads.cm0.*.jsonl")) for j in S.done(g)}
def key(k):
    v = Q.H[k]; t = [x["ti"] for x in v.values()]; return (-sum(1 for x in t if x == t[0] == 0), min(x["vi"] for x in v.values()), k)
H = [k for k, v in Q.H.items() if all(x["lv"] == 223 and x["snd"] == 1 for x in v.values()) and k not in had]
print(",".join(f"{a}.{b}" for a, b in sorted(H, key=key)[:40]))