"""Review of N-05: the commands around the first oversized command of the captured tasks of trigger line 18. Reads only."""
import json, pickle, struct, zlib
q = pickle.load(open("C:/data/N64/runs/pool/cap2/rsp_vc_all_18.pkl", "rb"))
for c in q["tasks"]:
    ram = zlib.decompress(c["ram"]); a, n = c["list"]; l = list(struct.iter_unpack(">II", ram[a:a + n]))
    big = [i for i, (w, b) in enumerate(l) if b & 0xFFFF > 0x600 and ((w >> 24 == 8 and not w >> 16 & 8) or w >> 24 in (2, 10))]
    print(c["vi"], c["task"] + 1, hex(a), n // 8, big[:12]); g = big[0]
    print(" ".join(f"{i}:{l[i][0]:08x},{l[i][1]:08x}" for i in range(g - 14, g + 6)))
L = open("C:/data/N64/runs/rsp_pictures/all.jsonl").read().splitlines()
for x in L:
    r = json.loads(x)
    if r["line"] == 18: print("power-on replay of line 18: alive", r["alive"], "first", r["first"], "level", r["level"], [(o.get("task"), hex(o.get("end") or 0)) for o in r["odd"][:4]])
print("alive lines", [json.loads(x)["line"] for x in L if json.loads(x)["alive"]])
