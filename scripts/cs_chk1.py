"""Does my play from a state equal the full power-on play of con_play.py for rf_4?"""
import glob, json
import cs_lib as S
a = {s: json.load(open(f"runs/snd/saveflag_rf4_ii{n}_len.json")) for s, n in (("con12", 12), ("con28", 28))}
rf4 = json.load(open("runs/library/saveflag_rf4.json"))["input"]
for g in glob.glob("runs/cs/replay.*.jsonl"):
    for r in S.done(g):
        if r["id"] == "rf602_3":
            z = r["sizes"]; L = a[r["set"]]
            at = [i for i in range(len(L) - 30) if L[i:i + 30] == z[-31:-1]]
            print(r["set"], r["vi"], r["poll"], r["end"], r["st"], r["wr"], "sizes found in the full play at", at, "of", len(L)); print(z)
q = [json.loads(l) for l in open("runs/cs/stored.jsonl")]
q = next(x for x in q if x["id"] == "rf602_3")["input"]
print("first difference to rf_4:", next((i for i, (x, y) in enumerate(zip(q, rf4)) if x != y), None), len(q))