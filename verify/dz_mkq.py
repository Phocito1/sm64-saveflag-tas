"""Write the first job lists of the S-13/S-14 review. python verify/dz_mkq.py"""
import json, pathlib, random
ROOT = pathlib.Path(__file__).resolve().parents[1]; D = ROOT / "runs/dz_review"; D.mkdir(exist_ok=True)
C7 = ["h602_12", "h602_9", "h601_3", "h121_0", "h602_13", "h603_12", "h605_1"]
# stereo control: same header trick as cand_h602_9_st: take over the polls in which rf4's stereo list differs from rf4 (menu only)
a = json.load(open(ROOT / "runs/co/cand_h602_9.json"))["input"]; b = json.load(open(ROOT / "runs/co/cand_h602_9_st.json"))["input"]
diff = [i for i in range(min(len(a), len(b))) if a[i] != b[i]]
print("stereo list differs at", len(diff), "polls", diff[:3], diff[-3:], len(a), len(b))
x = json.load(open(ROOT / "runs/co/cand_h602_12.json")); y = list(x["input"])
assert len(a) == len(b) == len(y) and all(a[i] == y[i] for i in diff)
for i in diff: y[i] = b[i]
json.dump(dict(input=y, note="S-14 review, stereo control of cand_h602_12"), open(D / "h602_12_st.json", "w"))
q = []
XR = "set=ii dll=external/n64headless_xr/libn64.dll knobs=a:2"
for n in C7: q.append(f"verify/xr_play.py runs/dz_review/xr_{n}.ii8.json runs/co/cand_{n}.json {XR}" + (" shot=runs/dz_review/pic/xr_h602_12" if n == "h602_12" else "") + f" > runs/dz_review/xr_{n}.ii8.json")
q.append(f"verify/xr_play.py runs/dz_review/xr_h602_12_st.ii8.json runs/dz_review/h602_12_st.json {XR} > runs/dz_review/xr_h602_12_st.ii8.json")
for n in C7:
    for ph in (0, 30, 1435, 366, 733, 1099): q.append(f"verify/dz_play.py cm_{n}_{ph} runs/co/cand_{n}.json cm ii knobs=3:32,5:5,4:{ph} stop=5700 > runs/dz_review/cm_{n}_{ph}.json")
for n in C7:
    for k in (12, 28): q.append(f"verify/dz_play.py con{k}_{n} runs/co/cand_{n}.json ax ii knobs=3:{k} stop=5700 > runs/dz_review/con{k}_{n}.json")
q.append("verify/dz_play.py c0_h602_9 runs/co/cand_h602_9.json co ii knobs=3:2,4:1,5:339 > runs/dz_review/c0_h602_9.json")
q.append("verify/dz_play.py c0_h602_12 runs/co/cand_h602_12.json co ii knobs=3:2,4:1,5:339 stop=5700 > runs/dz_review/c0_h602_12.json")
def wide(i):   # same rule as scripts/co_cloud.py, copied
    r = random.Random(f"wide{i}")
    return {4: 1, 5: r.randint(270, 420), 8: i, 12: r.randint(0, 4), 11: r.choice([0, 0, 1, 2, 4, 8, 12]), 10: r.randint(0, 4), 7: r.choice([0, 0, r.randint(0, 2250000)]), 1: r.choice([0, r.randint(0, 2000)]), 13: r.randint(-2430, 2430)}
q.append("verify/dz_play.py w21_h602_12 runs/co/cand_h602_12.json co ii knobs=3:2," + ",".join(f"{k}:{v}" for k, v in wide(21).items()) + " > runs/dz_review/w21_h602_12.json")
(D / "q1.txt").write_text("\n".join(q) + "\n"); print(len(q), "jobs")
print("recorded knobs of w21:", {k: v for k, v in json.load(open(ROOT / "runs/co/full_h602_12.w21.json")).items() if k == "knobs"}, wide(21))
